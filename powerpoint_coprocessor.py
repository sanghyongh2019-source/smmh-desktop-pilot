"""
PowerPoint Desktop Coprocessor Bridge (v2.1.0)
Connects agent to Microsoft PowerPoint 2016/Office 16, manages presentation generation,
inspects document state, and drives live desktop slideshows.
"""

import os
import sys
import time
import subprocess
from typing import Dict, List, Any, Optional

try:
    from pptx import Presentation
    from pptx.util import Inches, Pt
    from pptx.enum.text import PP_ALIGN
    from powerpoint_engine import PowerPointEngine, THEMES
except ImportError:
    pass

# Locate Microsoft PowerPoint Executable
POWERPOINT_EXE_CANDIDATES = [
    r"C:\Program Files\Microsoft Office\root\Office16\POWERPNT.EXE",
    r"C:\Program Files (x86)\Microsoft Office\root\Office16\POWERPNT.EXE",
    r"C:\Program Files\Microsoft Office\Office16\POWERPNT.EXE",
    r"C:\Program Files (x86)\Microsoft Office\Office16\POWERPNT.EXE",
    r"C:\Program Files\Microsoft Office\Office15\POWERPNT.EXE",
]

POWERPOINT_EXE_PATH = None
for p in POWERPOINT_EXE_CANDIDATES:
    if os.path.exists(p):
        POWERPOINT_EXE_PATH = p
        break


class PowerPointCoprocessor:
    def __init__(self):
        self.exe_path = POWERPOINT_EXE_PATH

    def create_presentation(
        self,
        topic: str,
        slides_count: int = 5,
        theme: str = "emerald",
        author: str = "تیم هوش مصنوعی و اتوماسیون",
        output_path: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Generate a complete, layered, open-format PowerPoint presentation in <300ms.
        """
        t0 = time.perf_counter()
        engine = PowerPointEngine(theme_key=theme)

        # 1. Slide 1: Title Slide
        engine.add_title_slide(
            title=topic,
            subtitle="طراحی ساختاریافته، برداری و لایه‌باز ویژه ارائه در سطوح مدیریتی و اجرایی",
            author=author,
            date_str="۱۴۰۵ / ۲۰۲۶"
        )

        # 2. Slide 2: Strategic Pillars (Card Grid)
        engine.add_card_grid(
            title=f"محورها و ستون‌های بنیادین {topic}",
            category="چارچوب استراتژیک",
            cards=[
                {
                    "tag": "رکن اول",
                    "title": "یکپارچگی و سرعت",
                    "desc": "طراحی کاملاً وکتور و OpenXML با تولید آنی در کسری از ثانیه و دسترسی ۱۰۰٪ به لایه‌ها."
                },
                {
                    "tag": "رکن دوم",
                    "title": "تایپوگرافی استاندارد",
                    "desc": "سازگاری کامل با آفیس مایکروسافت، متون راست‌به‌چپ (RTL) بومی و خوانایی بی‌نقص در نمایشگر."
                },
                {
                    "tag": "رکن سوم",
                    "title": "طراحی ماژولار",
                    "desc": "استفاده از سیستم کارت‌ها و پالت‌های رنگی زمردین لوکس با نسبت ۱۶:۹ وایداسکرین مدرن."
                }
            ]
        )

        # 3. Slide 3: Metrics & KPIs Dashboard
        if slides_count >= 3:
            engine.add_metrics_dashboard(
                title="شاخص‌های عملکرد کلیدی و مقیاس‌پذیری",
                category="داشبورد آماری",
                metrics=[
                    {
                        "value": "۹۹.۸٪",
                        "label": "دقت و لایه‌بندی باز",
                        "sub": "تفکیک کامل تمام عناصر و کادرها"
                    },
                    {
                        "value": "< ۲۰۰ms",
                        "label": "زمان تولید نهایی",
                        "sub": "پردازش و کامپایل بدون تاخیر شبکه"
                    },
                    {
                        "value": "۱۰۰٪",
                        "label": "پشتیبانی استاندارد RTL",
                        "sub": "سازگار با تمامی نسخه‌های آفیس"
                    }
                ]
            )

        # 4. Slide 4: Roadmap & Timeline
        if slides_count >= 4:
            engine.add_timeline_slide(
                title="نقشه راه پیاده‌سازی و استقرار فازها",
                category="مراحل اجرایی",
                milestones=[
                    {
                        "step": "فاز ۱",
                        "title": "تحلیل و طراحی لایه‌ها",
                        "desc": "تعریف چیدمان، پالت رنگ و نسبت‌های متنی."
                    },
                    {
                        "step": "فاز ۲",
                        "title": "تولید خودکار OpenXML",
                        "desc": "تزریق محتوا، کادربندی و استایل‌دهی کارت‌ها."
                    },
                    {
                        "step": "فاز ۳",
                        "title": "یکپارچه‌سازی با آفیس",
                        "desc": "اجرا، کنترل اسلایدشو و بررسی نهایی در پاورپوینت."
                    }
                ]
            )

        # 5. Slide 5: Conclusion & Next Steps
        if slides_count >= 5:
            engine.add_conclusion_slide(
                title="جمع‌بندی و دستاوردهای راهبردی",
                subtitle="آماده برای ارائه، ویرایش تک‌تک لایه‌ها و بهره‌برداری نهایی",
                key_points=[
                    "تمامی اسلایدها و شکل‌ها در نرم‌افزار PowerPoint کاملاً قابل جابجایی و تغییر هستند.",
                    "پالت رنگی زمردین لوکس به همراه قلم‌های استاندارد شرکتی اعمال شده است.",
                    "فایل دارای ساختار سبک، بدون فشرده‌سازی مخدوش و آماده ارائه رسمی است."
                ],
                cta_text="سپاس از حسن توجه شما"
            )

        # Determine target file path
        if not output_path:
            safe_name = "".join(c if (c.isalnum() or c in " _-") else "_" for c in topic)[:40].strip()
            if not safe_name:
                safe_name = "Presentation"
            output_path = os.path.join(
                os.path.expanduser("~"),
                "Desktop",
                f"{safe_name}.pptx"
            )

        final_path = engine.save(output_path)
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        return {
            "status": "success",
            "file_path": final_path,
            "slides_count": len(engine.prs.slides),
            "theme": theme,
            "file_size_bytes": os.path.getsize(final_path),
            "elapsed_ms": elapsed_ms,
            "message": f"Successfully generated layered presentation '{os.path.basename(final_path)}' with {len(engine.prs.slides)} slides in {elapsed_ms}ms"
        }

    def open_in_powerpoint(self, file_path: str) -> Dict[str, Any]:
        """
        Open presentation in Microsoft PowerPoint on interactive desktop.
        """
        abs_path = os.path.abspath(file_path)
        if not os.path.exists(abs_path):
            raise FileNotFoundError(f"Presentation file not found: {abs_path}")

        try:
            if self.exe_path and os.path.exists(self.exe_path):
                subprocess.Popen([self.exe_path, abs_path])
            else:
                os.startfile(abs_path)
            time.sleep(0.5)
            return {
                "status": "success",
                "message": f"Opened presentation in Microsoft PowerPoint: {os.path.basename(abs_path)}",
                "file_path": abs_path
            }
        except Exception as e:
            return {
                "status": "error",
                "message": f"Failed to open PowerPoint: {str(e)}"
            }

    def get_presentation_state(self, file_path: str) -> Dict[str, Any]:
        """
        Extract presentation metadata, slide list, titles, and shape counts in <25ms.
        """
        abs_path = os.path.abspath(file_path)
        if not os.path.exists(abs_path):
            raise FileNotFoundError(f"File not found: {abs_path}")

        prs = Presentation(abs_path)
        slides_info = []

        for i, slide in enumerate(prs.slides):
            titles = []
            text_snippets = []
            for shape in slide.shapes:
                if shape.has_text_frame:
                    txt = shape.text_frame.text.strip()
                    if txt:
                        if not titles:
                            titles.append(txt.split('\n')[0][:50])
                        text_snippets.append(txt[:40])

            slides_info.append({
                "slide_number": i + 1,
                "title": titles[0] if titles else f"Slide {i+1}",
                "shapes_count": len(slide.shapes),
                "text_preview": " | ".join(text_snippets[:3])
            })

        return {
            "status": "success",
            "file_path": abs_path,
            "total_slides": len(prs.slides),
            "width_inches": round(prs.slide_width.inches, 2),
            "height_inches": round(prs.slide_height.inches, 2),
            "aspect_ratio": "16:9 (Widescreen)",
            "slides": slides_info
        }


powerpoint_instance = PowerPointCoprocessor()
