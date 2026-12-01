"""
photoshop_coprocessor.py - Hybrid Adobe Photoshop Coprocessor for Computer Use Plugin (v2.0.0).
Combines:
  1. Ultra-fast TCP Generator Socket Bridge (Port 49494, TripleDES encrypted, <50ms)
  2. Native Windows COM Automation Fallback (Photoshop.Application.DoJavaScript)
  3. Canvas ROI Export and Layer Hierarchy Extraction
"""
import os
import sys
import json
import time
import socket
import struct
import hashlib
import tempfile
import subprocess
from typing import Dict, Any, List, Optional, Tuple

import warnings
warnings.filterwarnings("ignore", category=UserWarning)

try:
    from cryptography.hazmat.decrepit.ciphers.algorithms import TripleDES
except ImportError:
    try:
        from cryptography.hazmat.primitives.ciphers.algorithms import TripleDES
    except ImportError:
        TripleDES = None

try:
    from cryptography.hazmat.primitives.ciphers import Cipher, modes
    from cryptography.hazmat.primitives import padding
except ImportError:
    Cipher = None

HOST = "127.0.0.1"
PORT = 49494
PASSWORD = "antigravity"

PHOTOSHOP_EXE_PATH = r"C:\Program Files\Adobe\Adobe Photoshop 2025\Photoshop.exe"

class PhotoshopCoprocessor:
    def __init__(self, host: str = HOST, port: int = PORT, password: str = PASSWORD):
        self.host = host
        self.port = port
        self.password = password
        self._key = None
        self._iv = bytes.fromhex("000000005d260000")
        if TripleDES and Cipher:
            self._key = hashlib.pbkdf2_hmac("sha1", self.password.encode("utf-8"), b"Adobe Photoshop", 1000, 24)

    def is_photoshop_running(self) -> bool:
        """Check if Photoshop process is active or listening on port 49494."""
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
                probe.settimeout(0.3)
                if probe.connect_ex((self.host, self.port)) == 0:
                    return True
        except Exception:
            pass
        try:
            out = subprocess.check_output('tasklist /fo csv /nh', shell=True, text=True)
            out_lower = out.lower()
            return "photoshop.exe" in out_lower or "photos~1.exe" in out_lower
        except Exception:
            return False

    def ensure_photoshop_running(self, wait_seconds: float = 15.0) -> bool:
        """Ensures Photoshop is running, auto-launching in its correct directory if needed."""
        if self.is_photoshop_running():
            return True
        exe_path = PHOTOSHOP_EXE_PATH if (PHOTOSHOP_EXE_PATH and os.path.exists(PHOTOSHOP_EXE_PATH)) else "Photoshop.exe"
        ps_dir = os.path.dirname(exe_path) if os.path.isabs(exe_path) else os.getcwd()
        try:
            flags = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS
            subprocess.Popen([exe_path], cwd=ps_dir, creationflags=flags)
        except Exception:
            try:
                os.startfile(exe_path)
            except Exception:
                pass

        t_end = time.time() + wait_seconds
        while time.time() < t_end:
            time.sleep(1.0)
            if self.is_photoshop_running():
                return True
        return self.is_photoshop_running()

    def _encrypt(self, data: bytes) -> bytes:
        padder = padding.PKCS7(64).padder()
        padded_data = padder.update(data) + padder.finalize()
        cipher = Cipher(TripleDES(self._key), modes.CBC(self._iv))
        encryptor = cipher.encryptor()
        return encryptor.update(padded_data) + encryptor.finalize()

    def _decrypt(self, data: bytes) -> bytes:
        cipher = Cipher(TripleDES(self._key), modes.CBC(self._iv))
        decryptor = cipher.decryptor()
        padded_data = decryptor.update(data) + decryptor.finalize()
        unpadder = padding.PKCS7(64).unpadder()
        return unpadder.update(padded_data) + unpadder.finalize()

    def eval_jsx_socket(self, jsx_code: str, timeout: float = 60.0) -> Tuple[bool, str]:
        """Execute ExtendScript via TCP socket (Adobe Generator protocol)."""
        if not self._key:
            return False, "Cryptography library not loaded for socket encryption"
        s = None
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.settimeout(timeout)
            s.connect((self.host, self.port))

            jsx_bytes = jsx_code.encode("utf-8")
            payload = struct.pack(">III", 1, 1, 2) + jsx_bytes
            enc_payload = self._encrypt(payload)

            msg_len = len(enc_payload) + 4
            header = struct.pack(">Ii", msg_len, 0)
            s.sendall(header + enc_payload)

            resp_header = s.recv(8)
            if not resp_header or len(resp_header) < 8:
                return False, "Empty or truncated header from Photoshop"

            r_len, r_status = struct.unpack(">Ii", resp_header)
            payload_len = r_len - 4

            enc_resp = b""
            while len(enc_resp) < payload_len:
                chunk = s.recv(min(4096, payload_len - len(enc_resp)))
                if not chunk:
                    break
                enc_resp += chunk

            dec_resp = self._decrypt(enc_resp)
            result_bytes = dec_resp[12:]
            return True, result_bytes.decode("utf-8", errors="replace")
        except Exception as exc:
            return False, str(exc)
        finally:
            if s:
                try:
                    s.close()
                except Exception:
                    pass

    def eval_jsx_com(self, jsx_code: str, timeout: float = 60.0) -> Tuple[bool, str]:
        """Execute ExtendScript via Windows COM Automation (Robust Fallback via temporary JSX file)."""
        temp_jsx_path = os.path.join(tempfile.gettempdir(), f"ps_script_{int(time.time()*1000)%100000}.jsx")
        vbs_path = os.path.join(tempfile.gettempdir(), f"ps_com_{int(time.time()*1000)%100000}.vbs")
        
        try:
            with open(temp_jsx_path, "w", encoding="utf-8") as f_jsx:
                f_jsx.write(jsx_code)

            escaped_jsx_path = temp_jsx_path.replace('"', '""')
            vbs_code = f'''On Error Resume Next
Dim ps, fso, f, code, res
Set ps = GetObject(, "Photoshop.Application")
If Err.Number <> 0 Then
    Err.Clear
    Set ps = CreateObject("Photoshop.Application")
End If
If Err.Number <> 0 Then
    WScript.Echo "ERROR: Photoshop is not running"
    WScript.Quit 1
End If
On Error GoTo 0
Set fso = CreateObject("Scripting.FileSystemObject")
Set f = fso.OpenTextFile("{escaped_jsx_path}", 1)
code = f.ReadAll()
f.Close()
res = ps.DoJavaScript(code)
WScript.Echo res
'''
            with open(vbs_path, "w", encoding="utf-8") as f_vbs:
                f_vbs.write(vbs_code)

            proc = subprocess.run(
                ["cscript", "//nologo", vbs_path],
                capture_output=True, text=True, timeout=timeout
            )
            output = proc.stdout.strip()
            if proc.returncode != 0 or output.startswith("ERROR:"):
                return False, output or proc.stderr.strip() or "COM execution failed"
            return True, output
        except Exception as exc:
            return False, str(exc)
        finally:
            for p in (temp_jsx_path, vbs_path):
                if os.path.exists(p):
                    try:
                        os.remove(p)
                    except Exception:
                        pass

    def eval_jsx(self, jsx_code: str, timeout: float = 60.0) -> Dict[str, Any]:
        """
        Hybrid Evaluator:
        1. Fast check if Photoshop process exists (<5ms).
        2. Tries ultra-fast TCP Generator Socket (<40ms).
        3. Automatically falls back to native Windows COM Automation.
        """
        t0 = time.perf_counter()
        ps_running = self.is_photoshop_running()
        if not ps_running:
            return {
                "ok": False,
                "error": "Photoshop is not running",
                "photoshop_running": False,
                "suggestion": "Launch Photoshop first via computer_photoshop_launch or open Adobe Photoshop 2025.",
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2)
            }

        # Method 1: TCP Socket (<40ms)
        ok, res = self.eval_jsx_socket(jsx_code, timeout=timeout)
        if ok:
            return {
                "ok": True,
                "method": "tcp_socket_generator",
                "result": res,
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2)
            }

        # Method 2: COM Automation Fallback
        ok_com, res_com = self.eval_jsx_com(jsx_code, timeout=timeout)
        if ok_com:
            return {
                "ok": True,
                "method": "windows_com_automation",
                "result": res_com,
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2)
            }

        return {
            "ok": False,
            "error": f"Socket failed: {res} | COM failed: {res_com}",
            "photoshop_running": True,
            "suggestion": "Ensure Remote Connections is enabled in Photoshop (Edit > Preferences > Plug-ins > Enable Remote Connections, Password: antigravity).",
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2)
        }

    def get_document_state(self) -> Dict[str, Any]:
        """Extract full document metadata, color mode, dimensions, and layer hierarchy."""
        jsx = """
(function() {
    function jsonStringify(obj) {
        if (obj === null) return "null";
        if (typeof obj === "undefined") return "null";
        if (typeof obj === "number" || typeof obj === "boolean") return String(obj);
        if (typeof obj === "string") return '"' + obj.replace(/\\\\/g, '\\\\\\\\').replace(/"/g, '\\\\"').replace(/\\n/g, '\\\\n').replace(/\\r/g, '\\\\r') + '"';
        if (obj instanceof Array) {
            var arr = [];
            for (var i = 0; i < obj.length; i++) arr.push(jsonStringify(obj[i]));
            return "[" + arr.join(",") + "]";
        }
        if (typeof obj === "object") {
            var props = [];
            for (var k in obj) {
                if (obj.hasOwnProperty(k)) props.push('"' + k + '":' + jsonStringify(obj[k]));
            }
            return "{" + props.join(",") + "}";
        }
        return '"' + String(obj) + '"';
    }

    if (app.documents.length === 0) {
        return jsonStringify({error: "NO_ACTIVE_DOCUMENT"});
    }
    var doc = app.activeDocument;
    function serializeLayer(l) {
        var obj = {
            id: l.id,
            name: l.name,
            visible: l.visible,
            opacity: Math.round(l.opacity),
            blendMode: l.blendMode.toString()
        };
        try {
            var b = l.bounds;
            obj.bounds = [b[0].as('px'), b[1].as('px'), b[2].as('px'), b[3].as('px')];
        } catch(e) {}
        if (l.typename === "ArtLayer") {
            obj.kind = l.kind.toString();
            if (l.kind === LayerKind.TEXT) {
                try {
                    obj.text = l.textItem.contents;
                    obj.fontSize = l.textItem.size.as('pt');
                } catch(e) {}
            }
        } else if (l.typename === "LayerSet") {
            obj.kind = "GROUP";
            obj.children = [];
            for (var i = 0; i < l.layers.length; i++) {
                obj.children.push(serializeLayer(l.layers[i]));
            }
        }
        return obj;
    }

    var tree = [];
    for (var i = 0; i < doc.layers.length; i++) {
        tree.push(serializeLayer(doc.layers[i]));
    }

    var activeLayerName = doc.activeLayer ? doc.activeLayer.name : null;

    return jsonStringify({
        name: doc.name,
        width_px: doc.width.as('px'),
        height_px: doc.height.as('px'),
        resolution_dpi: doc.resolution,
        colorMode: doc.mode.toString(),
        activeLayer: activeLayerName,
        layersCount: doc.layers.length,
        layers: tree
    });
})();
"""
        res = self.eval_jsx(jsx)
        if not res.get("ok"):
            return res
        try:
            parsed = json.loads(res.get("result", "{}"))
            res["data"] = parsed
        except Exception:
            pass
        return res

    def edit_layer(
        self,
        layer_name: str,
        action: str,
        set_text: Optional[str] = None,
        visible: Optional[bool] = None,
        opacity: Optional[float] = None,
        new_name: Optional[str] = None
    ) -> Dict[str, Any]:
        """Modify layer properties directly via JSX."""
        escaped_name = layer_name.replace('"', '\\"')
        jsx_parts = [
            f'var l = null;',
            f'try {{ l = app.activeDocument.layers.getByName("{escaped_name}"); }} catch(e) {{',
            f'  // Recursive find',
            f'  function findL(parent) {{',
            f'    for(var i=0; i<parent.layers.length; i++) {{',
            f'      if(parent.layers[i].name === "{escaped_name}") return parent.layers[i];',
            f'      if(parent.layers[i].typename === "LayerSet") {{',
            f'        var found = findL(parent.layers[i]); if(found) return found;',
            f'      }}',
            f'    }}',
            f'    return null;',
            f'  }}',
            f'  l = findL(app.activeDocument);',
            f'}}',
            f'if(!l) throw new Error("Layer not found: {escaped_name}");'
        ]

        if action == "set_text" and set_text is not None:
            esc_txt = set_text.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\r')
            jsx_parts.append(f'l.textItem.contents = "{esc_txt}";')
        elif action == "set_visibility" and visible is not None:
            jsx_parts.append(f'l.visible = {"true" if visible else "false"};')
        elif action == "set_opacity" and opacity is not None:
            jsx_parts.append(f'l.opacity = {max(0, min(100, float(opacity)))};')
        elif action == "rename" and new_name is not None:
            esc_new = new_name.replace('"', '\\"')
            jsx_parts.append(f'l.name = "{esc_new}";')
        elif action == "duplicate":
            jsx_parts.append(f'l.duplicate();')
        elif action == "delete":
            jsx_parts.append(f'l.remove();')
        elif action == "select":
            jsx_parts.append(f'app.activeDocument.activeLayer = l;')

        jsx_parts.append(f'"SUCCESS: {action} applied to layer {escaped_name}";')
        full_jsx = "(function() { " + "\n".join(jsx_parts) + " })();"
        return self.eval_jsx(full_jsx)

    def export_canvas(self, output_path: Optional[str] = None, quality: int = 80) -> Dict[str, Any]:
        """Export active document canvas directly to disk without UI clutter."""
        if not output_path:
            output_path = os.path.join(tempfile.gettempdir(), f"ps_canvas_{int(time.time()*1000)%100000}.jpg")

        escaped_path = output_path.replace('\\', '/')
        q_val = max(1, min(12, int(quality / 8.33)))
        jsx = f"""
(function() {{
    if (app.documents.length === 0) return "ERROR: No active document";
    var doc = app.activeDocument;
    var file = new File("{escaped_path}");
    var opts = new JPEGSaveOptions();
    opts.quality = {q_val};
    doc.saveAs(file, opts, true, Extension.LOWERCASE);
    return "EXPORTED: " + file.fsName;
}})();
"""
        res = self.eval_jsx(jsx)
        if res.get("ok"):
            res["file_path"] = output_path
        return res

# Global instance
photoshop_instance = PhotoshopCoprocessor()
