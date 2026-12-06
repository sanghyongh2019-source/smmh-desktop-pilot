---
name: smmh-desktop-pilot
description: پلاگین Computer Use برای Google Antigravity روی ویندوز: کنترل کامل کامپیوتر شامل کیبورد، ماوس و بینایی صفحه‌نمایش در همه نرم‌افزارها (از جمله Photoshop 2025، PowerPoint، مرورگرها و هر برنامه ویندوزی) با ۳۳ ابزار فوق‌سریع و بدون نیاز به نصب دستی پایتون
---

# مهارت SMMH Desktop Pilot (Computer Use): کنترل کامل ویندوز (نسخه ۲.۴.۰)

در این نگارش، با تجمیع ابزارهای خرد داخل `computer_macro_pipeline` و `computer_quick_action`، تعداد ابزارهای ارسالی در هر نوبت به **۳۳ ابزار هسته‌ای و فوق‌سریع** کاهش یافت تا مصرف توکن پایه به شدت پایین بیاید.

---

## ۱. قوانین طلایی سرعت و کاهش مصرف توکن

1. **انتقال کارهای وب به ساب‌ایجنت `browser`:**
   - برای ناوبری، پر کردن فرم‌ها یا لاگین در سایت‌ها (مثل Device Login گیت‌هاب)، مستقیماً از ساب‌ایجنت `browser` (`Model="flash"`) استفاده کنید؛ نه اسکرین‌شات و کلیک روی کروم دسکتاپ! (مگر زمانی که کاربر صراحتاً پروفایل کروم شخصی یا بوکمارک لوکال را بخواهد.)
2. **تصمیم‌گیری‌های پیچیده (مدل بومی آنتی‌گراویتی روی Hydrogen High/Medium):**
   - تحلیل وضعیت پنجره‌ها، طراحی معماری اسلایدها، دستکاری ساختار لایه‌های فتوشاپ و تشخیص ریشه‌ای خطاها مستقیماً توسط مدل بومی آنتی‌گراویتی انجام می‌شود.
3. **بسته‌بندی زنجیره‌های کلیک و تایپ در ۱ نوبت:**
   - هرگز `click`، `type`، `smart_wait` و `screenshot` را در نوبت‌های جداگانه صدا نزنید؛ همگی را در `computer_macro_pipeline` با `capture_after: true` در **یک نوبت** اجرا کنید (هر دو کلید `action` و `type` پشتیبانی می‌شوند).
4. **اولویت با UIA فشرده و اسکرین‌شات پنجره فعال:**
   - برای خواندن دکمه‌ها یا وضعیت پنجره، ابتدا `computer_uia_dump_tree(compact=true)` را اجرا کنید.
   - هنگام نیاز به تصویر، از `computer_take_screenshot(active_window_only=true)` استفاده کنید (شامل متادیتای پنجره فعال، رزولوشن و مکان ماوس بدون نیاز به ابزار اضافی).
5. **کارهای سبک زیرمجموعه‌ای:**
   - هنگام ارجاع کارهای کلیک پرتعداد به `desktop_runner`، از `Model="flash_lite"` (یا `flash`) استفاده کنید.

---

## ۲. جدول ۳۳ ابزار هسته‌ای سرور (v2.4.0)

| بخش | ابزارها |
| :--- | :--- |
| **اجرای یکپارچه و ماکرو (۱ نوبتی)** | `computer_macro_pipeline` (شامل click, double_click, right_click, move, scroll, type, click_and_type, uia_click, hotkey, smart_wait, wait, focus_window, navigate_url, screenshot), `computer_click_and_type` |
| **ناوبری، مرورگر و شورت‌کات‌ها** | `computer_open_bookmark`, `computer_open_browser`, `computer_navigate_url`, `computer_quick_action` (شامل `clipboard_get`/`clipboard_set`), `computer_hotkey`, `computer_launch_app` |
| **UIA، پنجره‌ها و تصویربرداری** | `computer_uia_find_and_click`, `computer_uia_dump_tree`, `computer_smart_wait`, `computer_take_screenshot`, `computer_get_windows`, `computer_focus_window`, `computer_snap_window`, `computer_mouse_click`, `computer_mouse_drag`, `computer_keyboard_type` |
| **استودیوی پاورپوینت لایه‌باز** | `computer_powerpoint_create`, `computer_powerpoint_open`, `computer_powerpoint_get_state`, `computer_powerpoint_add_slide`, `computer_powerpoint_edit_slide`, `computer_powerpoint_slideshow` |
| **کوپروسسور دوگانه فتوشاپ** | `computer_photoshop_launch`, `computer_photoshop_eval_jsx`, `computer_photoshop_get_state`, `computer_photoshop_edit_layer`, `computer_photoshop_export_canvas`, `computer_photoshop_select_tool` |
| **پایش و مدیریت سرور** | `computer_get_telemetry_report`, `computer_trigger_auto_optimization`, `computer_restart_server` |
