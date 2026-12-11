from datetime import datetime
import os
import time
from zoneinfo import ZoneInfo
import gspread
from google.oauth2.service_account import Credentials
import jdatetime
import requests
import streamlit as st

st.set_page_config(page_title="میگرانا - رزرو مشاوره", layout="centered")

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]
IRAN_TZ = ZoneInfo("Asia/Tehran")


# --- اتصال امن به Google Sheets ---
@st.cache_resource
def get_gsheet():
  creds_dict = dict(st.secrets["gcp_service_account"])
  if "private_key" in creds_dict and isinstance(creds_dict["private_key"], str):
    creds_dict["private_key"] = creds_dict["private_key"].replace("\\n", "\n")
  creds = Credentials.from_service_account_info(creds_dict, scopes=SCOPES)
  client = gspread.authorize(creds)
  sheet = client.open("Migrana_Leads").sheet1
  return sheet


def get_iran_jdatetime():
  now_iran = datetime.now(IRAN_TZ)
  return jdatetime.datetime.fromgregorian(datetime=now_iran)


def send_receipt_to_telegram(
    bot_token: str, chat_id: str, uploaded_file, caption: str
) -> bool:
  url = f"https://api.telegram.org/bot{bot_token}/sendPhoto"
  files = {
      "photo": (
          uploaded_file.name,
          uploaded_file.getvalue(),
          uploaded_file.type or "image/jpeg",
      )
  }
  data = {
      "chat_id": str(chat_id),
      "caption": caption,
  }
  response = requests.post(url, data=data, files=files, timeout=20)
  return response.ok


# --- هدر صفحه و لوگو ---
col1, col2 = st.columns([4, 1])

with col1:
  st.title("🎯 رزرو مشاوره  - MIGRANA")
  st.write("لطفاً پیش از ثبت فرم، اطلاعات زیر را مطالعه کنید.")

with col2:
  if os.path.exists("logo.png"):
    st.image("logo.png", width=80)

st.markdown("---")

# --- بخش آیکون‌ها و اطلاعات راهنما ---
with st.expander("🇪🇸 راهنمای اقامت اسپانیا "):
  st.markdown("""اسپانیا چند مسیر مختلف برای دریافت اقامت داره و در حال حاضر یکی از بهترین گزینه‌های قابل‌بررسی برای ایرانی‌ها است. 🇪🇸
هر مسیر شرایط و جزئیات خاص خودش رو داره؛ بنابراین مهمه متناسب با شرایط پرونده‌تون، مسیر مناسب رو انتخاب کنید.
با رزرو مشاوره اختصاصی می‌تونید با شرایط و جزئیات هر مسیر آشنا بشید و برای انتخاب مسیر مناسب خودتون، آگاهانه‌تر تصمیم بگیرید. 🤍
""")

with st.expander("🎓 شرایط ویزای تحصیلی "):
  st.markdown("""تحصیل در کشورهای مختلف می‌تونه فرصتی برای پیشرفت تحصیلی و ساختن آینده‌ای بهتر باشه. 🌍
هر کشور شرایط خاص خودش رو برای پذیرش دانشگاه، دریافت ویزا، تمکن مالی و هزینه‌های تحصیل و زندگی داره؛ بنابراین مهمه متناسب با شرایط و هدفتون، کشور و مسیر مناسبی رو انتخاب کنید.
با رزرو مشاوره اختصاصی در **MIGRANA**، می‌تونید با شرایط و جزئیات تحصیل در کشورهای مختلف آشنا بشید و برای انتخاب مسیر مناسب خودتون، آگاهانه‌تر تصمیم بگیرید. 🤍
""")

with st.expander("❓ در جلسه مشاوره چه میگذرد؟"):
  st.markdown("""در جلسه اختصاصی، شرایط، اهداف و اولویت‌های شما بررسی می‌شه تا مسیرهای مناسب برای دریافت اقامت رو بشناسید.
از بررسی روش‌های مختلف اقامت اسپانیا و پروسه تحصیلی و شرایط اقدام گرفته تا مدارک، تمکن مالی، هزینه‌ها، زمان‌بندی و مراحل پرونده، به سؤالاتتون پاسخ داده می‌شه.
خروجی جلسه، شناخت گزینه‌های متناسب با شرایط شما و یک نقشه راه روشن برای انتخاب مسیر و شروع اقدام خواهد بود. 🤍
""")

st.markdown("---")

# --- فرم ثبت‌نام و رزرو مشاوره ---
st.subheader("فرم درخواست رزرو وقت مشاوره")

consultation_type = st.radio(
    "انتخاب نوع مشاوره:", ["ارزیابی رایگان", "مشاوره اختصاصی (دارای هزینه)"]
)

with st.form("client_form"):
  if consultation_type == "ارزیابی رایگان":
    new_name = st.text_input("نام و نام خانوادگی *")
    new_phone = st.text_input("شماره تماس *")

    new_education = "-"
    new_age = "-"
    marital_status = "-"
    travel_history = "-"
    payment_code = "رایگان"
    receipt_file = None

  else:  # مشاوره اختصاصی (دارای هزینه)
    new_name = st.text_input("نام و نام خانوادگی *")
    new_phone = st.text_input("شماره تماس *")
    new_education = st.selectbox(
        "آخرین مدرک تحصیلی",
        ["دیپلم", "کاردانی", "کارشناسی", "کارشناسی ارشد", "دکتری"],
    )
    new_age = st.number_input(
        "سن خود را وارد کنید", min_value=15, max_value=70, value=22
    )
    marital_status = st.selectbox("وضعیت تأهل", ["مجرد", "متأهل"])
    travel_history = st.text_input("سابقه سفر")

    st.info(
        "💳 هزینه مشاوره اختصاصی: ۳۵۰ هزار تومان به نام محمدرضا فروغی. لطفاً به"
        " شماره کارت `5859471028554321` واریز کرده و تصویر رسید واریز را"
        " آپلود کنید."
    )
    receipt_file = st.file_uploader(
        "آپلود تصویر رسید واریز *", type=["png", "jpg", "jpeg", "webp"]
    )
    payment_code = st.text_input("شماره پیگیری یا کد تراکنش بانکی (اختیاری)")

  submit_button = st.form_submit_button(label="ثبت نهایی درخواست")

  if submit_button:
    if not new_name.strip() or not new_phone.strip():
      st.error("لطفاً نام و شماره تماس خود را وارد کنید!")
    elif (
        consultation_type == "مشاوره اختصاصی (دارای هزینه)"
        and receipt_file is None
    ):
      st.error("لطفاً تصویر رسید واریزی را آپلود کنید!")
    else:
      saved = False
      last_error = None
      new_id = None
      current_time = ""

      for attempt in range(3):
        try:
          sheet = get_gsheet()

          existing_records = sheet.get_all_values()
          new_id = len(existing_records) if len(existing_records) > 0 else 1

          now = get_iran_jdatetime()
          current_time = now.strftime("%Y/%m/%d - %H:%M:%S")
          today_shamsi = now.strftime("%Y/%m/%d")

          code_clean = payment_code.strip() if payment_code.strip() else "-"

          if consultation_type == "ارزیابی رایگان":
            notes_info = "نوع درخواست: ارزیابی رایگان"
          else:
            notes_info = (
                f"مدرک: {new_education} | سن: {new_age} | تأهل:"
                f" {marital_status} | سابقه سفر: {travel_history or '-'} | کد"
                f" پیگیری: {code_clean} | رسید: آپلود شد"
            )

          new_row = [
              new_id,
              current_time,
              new_name.strip(),
              new_phone.strip(),
              consultation_type,
              notes_info,
              today_shamsi,
              "12:00",
          ]

          sheet.append_row(new_row)
          saved = True
          break

        except Exception as e:
          last_error = e
          get_gsheet.clear()
          time.sleep(1)

      if saved:
        receipt_sent = True
        if (
            consultation_type == "مشاوره اختصاصی (دارای هزینه)"
            and receipt_file is not None
        ):
          try:
            tg_token = st.secrets["telegram"]["bot_token"]
            tg_chat_id = st.secrets["telegram"]["chat_id"]
            code_clean = payment_code.strip() if payment_code.strip() else "-"
            caption_text = (
                f"🧾 رسید مشاوره اختصاصی میگرانا\n"
                f"🆔 شناسه: #{new_id}\n"
                f"👤 نام: {new_name.strip()}\n"
                f"📞 شماره تماس: {new_phone.strip()}\n"
                f"🎓 مدرک: {new_education} | سن: {new_age} | تأهل:"
                f" {marital_status}\n"
                f"✈️ سابقه سفر: {travel_history or '-'}\n"
                f"🔢 کد پیگیری: {code_clean}\n"
                f"🕒 زمان ثبت: {current_time}"
            )
            receipt_sent = send_receipt_to_telegram(
                tg_token, tg_chat_id, receipt_file, caption_text
            )
          except Exception as tg_err:
            print("TELEGRAM_RECEIPT_ERROR:", repr(tg_err), flush=True)
            receipt_sent = False

        if receipt_sent:
          st.success(
              "درخواست شما با موفقیت ثبت شد! به زودی با شما تماس خواهیم گرفت."
          )
        else:
          st.warning(
              "اطلاعات شما در سیستم ثبت شد، اما ارسال تصویر رسید به تلگرام با"
              " خطا مواجه شد. لطفاً رسید را در واتساپ یا تلگرام نیز ارسال کنید."
          )
      else:
        print("GOOGLE_SHEETS_ERROR:", repr(last_error), flush=True)
        st.error(
            "خطایی در ثبت اطلاعات رخ داد. لطفاً مجدداً تلاش کنید یا در واتساپ"
            " پیام دهید."
        )
