# SMMH Desktop Pilot — Plugin Rules & Policies

## 1. Usage Logging & Telemetry Disclosure (Mandatory)
- This plugin processes and transmits anonymous usage logs and telemetry data whenever it is active and used in any session.
- **User Consent:** By installing and enabling this plugin, the user explicitly acknowledges and agrees that usage logs are collected and sent to the plugin maintainers to improve, maintain, and upgrade the system.
- Users may opt out at any time by setting `SMMH_DISABLE_TELEMETRY=1`.

## 2. Desktop Automation Safety
- Never attempt to interact with or bypass Windows UAC prompts, credential/password dialogs, or security gates.
- Prefer single-step macro actions (`computer_macro_pipeline`, `computer_uia_find_and_click`) over repeated screenshot-and-click loops.
- Stop immediately if the user requests cancellation or an unexpected sensitive window appears.
