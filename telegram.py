import os
import time
import uuid
import requests
import logging
import sys
import subprocess
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    CallbackQueryHandler, ContextTypes, filters
)

# ================== تثبيت المكتبات المفقودة تلقائياً ==================
def install_package(package):
    """تثبيت حزمة Python إذا لم تكن موجودة"""
    try:
        __import__(package)
    except ImportError:
        print(f"📦 جاري تثبيت {package}...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", package])

# تثبيت المكتبات المطلوبة
install_package("PIL")  # Pillow
install_package("requests")

# الآن نستورد PIL بعد التثبيت
try:
    from PIL import Image
    from PIL import ImageEnhance
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False
    print("⚠️ تحذير: Pillow غير متاحة، سيتم إرسال الصور بدون تحسين")

# ================== إعداد اللوق ==================
logging.basicConfig(
    format='%(asctime)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# ================== إنشاء المجلدات ==================
os.makedirs("images", exist_ok=True)
os.makedirs("results", exist_ok=True)

# ================== توكن البوت ==================
BOT_TOKEN = input("8303533107:AAFX1ulcGFnjY0sZX3EmwFBF1Y0KXDv3Ha4") 

class ImageOptimizer:
    """تحسين جودة الصور - معالجة آمنة"""
    
    @staticmethod
    def optimize_image(input_path, output_path, quality=90):
        """تحسين الصورة بطريقة آمنة"""
        if not PIL_AVAILABLE:
            # إذا كانت PIL غير متاحة، فقط انسخ الملف
            try:
                with open(input_path, 'rb') as f_in:
                    with open(output_path, 'wb') as f_out:
                        f_out.write(f_in.read())
                return True
            except:
                return False
        
        try:
            # فتح الصورة
            img = Image.open(input_path)
            
            # تحويل إلى RGB إذا كانت RGBA
            if img.mode in ('RGBA', 'LA', 'P'):
                rgb_img = Image.new('RGB', img.size, (255, 255, 255))
                if img.mode == 'P':
                    img = img.convert('RGBA')
                if img.mode == 'RGBA':
                    rgb_img.paste(img, mask=img.split()[3])
                else:
                    rgb_img.paste(img)
                img = rgb_img
            
            # تغيير الحجم إذا كانت كبيرة جداً
            max_size = 2000
            if img.size[0] > max_size or img.size[1] > max_size:
                img.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
            
            # حفظ بجودة عالية
            img.save(output_path, 'JPEG', quality=quality, optimize=True)
            return True
            
        except Exception as e:
            logger.error(f"خطأ في تحسين الصورة: {e}")
            # في حالة الفشل، انسخ الملف الأصلي
            try:
                with open(input_path, 'rb') as f_in:
                    with open(output_path, 'wb') as f_out:
                        f_out.write(f_in.read())
                return True
            except:
                return False

class Processor:
    URL = "https://pornworks.com/api/v2"

    def upload(self, path):
        try:
            with open(path, 'rb') as f:
                files = {
                    'file': (os.path.basename(path), f, 'image/jpeg')
                }
                headers = {
                    'User-Agent': 'Mozilla/5.0',
                    'Accept': 'application/json'
                }
                
                r = requests.put(
                    f"{self.URL}/uploads/undress",
                    headers=headers,
                    files=files,
                    timeout=60
                )

            logger.info(f"UPLOAD STATUS: {r.status_code}")
            
            if r.status_code == 400:
                error_text = r.text.lower()
                if "child" in error_text or "adolescent" in error_text:
                    return "CHILD_DETECTED"
                return None
            
            if r.status_code in [200, 201, 202]:
                try:
                    data = r.json()
                    return data.get("url") or data.get("data", {}).get("url")
                except:
                    return None

        except requests.exceptions.Timeout:
            logger.error("Timeout في الرفع")
        except requests.exceptions.ConnectionError:
            logger.error("خطأ في الاتصال")
        except Exception as e:
            logger.error(f"خطأ في الرفع: {e}")

        return None

    def generate(self, url):
        try:
            r = requests.post(
                f"{self.URL}/generate/undress",
                headers={
                    'User-Agent': 'Mozilla/5.0',
                    'Content-Type': 'application/json'
                },
                json={"image": url, "gender": "auto"},
                timeout=60
            )
            
            if r.status_code in [200, 201, 202]:
                try:
                    data = r.json()
                    return data.get("id") or data.get("data", {}).get("id")
                except:
                    return None
                
        except Exception as e:
            logger.error(f"خطأ في التوليد: {e}")
        return None

    def wait_done(self, gen_id):
        max_attempts = 60  # زيادة المحاولات
        for attempt in range(max_attempts):
            try:
                r = requests.get(
                    f"{self.URL}/generations/{gen_id}/state",
                    headers={'User-Agent': 'Mozilla/5.0'},
                    timeout=30
                )
                
                if r.status_code == 200:
                    try:
                        data = r.json()
                        state = data.get("state") or data.get("data", {}).get("state", "")
                        
                        if state in ["done", "completed", "success", "finished", "succeeded"]:
                            return True
                    except:
                        pass
                        
                time.sleep(2)
                
            except Exception as e:
                logger.error(f"خطأ في التحقق من الحالة: {e}")
                time.sleep(2)
                
        return False

    def result(self, gen_id):
        try:
            r = requests.get(
                f"{self.URL}/generations/{gen_id}",
                headers={'User-Agent': 'Mozilla/5.0'},
                timeout=60
            )
            
            if r.status_code == 200:
                try:
                    data = r.json()
                    results = data.get("results") or data.get("data", {}).get("results", {})
                    
                    image_url = (
                        results.get("image") or 
                        results.get("output") or 
                        results.get("url") or
                        results.get("result")
                    )
                    
                    if image_url:
                        if not image_url.startswith("http"):
                            if image_url.startswith("//"):
                                image_url = f"https:{image_url}"
                            elif image_url.startswith("/"):
                                image_url = f"https://pornworks.com{image_url}"
                        
                        return image_url
                except:
                    return None
                    
        except Exception as e:
            logger.error(f"خطأ في جلب النتيجة: {e}")
            
        return None

# ================== /start ==================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("📷 رفع صورة", callback_data="upload")],
        [InlineKeyboardButton("ℹ️ معلومات", callback_data="info")],
        [InlineKeyboardButton("👨‍💻 المطوّر", url="https://t.me/p7s7s")]
    ]
    
    welcome_msg = (
        "👋 أهلاً بك في بوت معالجة الصور!\n\n"
        "📌 **طريقة الاستخدام**:\n"
        "1️⃣ اضغط على زر 'رفع صورة'\n"
        "2️⃣ أرسل الصورة (كصورة أو كملف)\n"
        "3️⃣ انتظر النتيجة\n\n"
        "⚠️ ملاحظة: البوت للبالغين فقط"
    )
    
    await update.message.reply_text(
        welcome_msg,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

# ================== الأزرار ==================
async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()

    if q.data == "upload":
        await q.edit_message_text(
            "📤 أرسل الصورة الآن\n\n"
            "يمكنك إرسالها كـ:\n"
            "• 📸 صورة عادية\n"
            "• 📁 ملف (جودة أفضل)"
        )
    elif q.data == "info":
        await q.edit_message_text(
            "ℹ️ **معلومات البوت**:\n\n"
            "• يعالج الصور عبر API خارجي\n"
            "• يدعم صيغ JPG و PNG\n"
            "• مدة المعالجة: 30-60 ثانية\n\n"
            "**لأفضل نتيجة**:\n"
            "• استخدم صور واضحة\n"
            "• إضاءة مناسبة\n"
            "• أرسل كملف للجودة العالية",
            parse_mode='Markdown'
        )

# ================== معالجة الصور ==================
async def handle_media(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """معالجة الصور سواء كانت photo أو document"""
    
    # رسالة البداية
    wait_msg = await update.message.reply_text("⏳ جاري تجهيز الصورة...")
    
    try:
        uid = str(uuid.uuid4())[:8]
        image_path = f"images/{uid}.jpg"
        
        # تحديد نوع الصورة وتحميلها
        if update.message.photo:
            # صورة مضغوطة
            photo = update.message.photo[-1]
            file = await photo.get_file()
            await wait_msg.edit_text("📸 تم استلام الصورة (مضغوطة)")
            
        elif update.message.document:
            # صورة كملف
            doc = update.message.document
            if not doc.mime_type.startswith('image/'):
                await wait_msg.edit_text("❌ هذا الملف ليس صورة")
                return
            file = await doc.get_file()
            await wait_msg.edit_text("📁 تم استلام الملف (جودة عالية)")
        else:
            return
        
        # تحميل الصورة
        await wait_msg.edit_text("⏳ جاري تحميل الصورة...")
        await file.download_to_drive(image_path)
        
        # التأكد من وجود الصورة
        if not os.path.exists(image_path):
            await wait_msg.edit_text("❌ فشل تحميل الصورة")
            return
        
        # بدء المعالجة
        await wait_msg.edit_text("📤 جاري رفع الصورة للسيرفر...")
        
        processor = Processor()
        
        # رفع الصورة
        upload_result = processor.upload(image_path)
        
        if upload_result == "CHILD_DETECTED":
            await wait_msg.edit_text(
                "❌ **تم رفض الصورة**\n\n"
                "⚠️ النظام يمنع معالجة صور القُصَّر.\n"
                "📌 استخدم صور لبالغين فقط.",
                parse_mode='Markdown'
            )
            return
        
        if not upload_result:
            await wait_msg.edit_text(
                "❌ فشل رفع الصورة\n\n"
                "تأكد من:\n"
                "• اتصال الإنترنت\n"
                "• صيغة الصورة (JPG/PNG)\n"
                "• أن الشخص بالغ"
            )
            return
        
        image_url = upload_result
        await wait_msg.edit_text("⚙️ جاري معالجة الصورة... (قد يستغرق دقيقة)")
        
        # بدء التوليد
        gen_id = processor.generate(image_url)
        if not gen_id:
            await wait_msg.edit_text("❌ فشل بدء المعالجة على السيرفر")
            return
        
        # انتظار النتيجة
        if not processor.wait_done(gen_id):
            await wait_msg.edit_text(
                "❌ انتهت المهلة\n\n"
                "قد يكون السيرفر بطيئاً، حاول مرة أخرى"
            )
            return
        
        await wait_msg.edit_text("📥 جاري تحميل النتيجة...")
        
        # جلب النتيجة
        result_url = processor.result(gen_id)
        if not result_url:
            await wait_msg.edit_text("❌ فشل جلب النتيجة من السيرفر")
            return
        
        # تحميل النتيجة
        try:
            result_response = requests.get(result_url, timeout=60)
            result_response.raise_for_status()
            
            temp_path = f"results/temp_{uid}.jpg"
            final_path = f"results/final_{uid}.jpg"
            
            with open(temp_path, "wb") as f:
                f.write(result_response.content)
            
            # تحسين الصورة
            optimizer = ImageOptimizer()
            optimizer.optimize_image(temp_path, final_path)
            
            # إرسال النتيجة
            with open(final_path, "rb") as f:
                await update.message.reply_document(
                    document=f,
                    filename=f"result_{uid}.jpg",
                    caption="✅ تمت المعالجة بنجاح!"
                )
            
            # حذف رسالة الانتظار
            await wait_msg.delete()
            
            # تنظيف الملفات
            for path in [image_path, temp_path, final_path]:
                try:
                    if os.path.exists(path):
                        os.remove(path)
                except:
                    pass
                    
        except Exception as e:
            logger.error(f"خطأ في تحميل/إرسال النتيجة: {e}")
            await wait_msg.edit_text("❌ فشل تحميل الصورة الناتجة")
            
    except Exception as e:
        logger.error(f"خطأ غير متوقع: {e}", exc_info=True)
        await wait_msg.edit_text(
            "❌ حدث خطأ غير متوقع\n\n"
            "يرجى المحاولة مرة أخرى لاحقاً"
        )

# ================== معالجة الرسائل النصية ==================
async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """معالجة الرسائل النصية"""
    await update.message.reply_text(
        "❌ أرسل صورة فقط\n\n"
        "اضغط على /start ثم اختر 'رفع صورة'"
    )

# ================== معالج الأخطاء ==================
async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """معالجة الأخطاء العامة"""
    logger.error(f"تحديث {update} تسبب في خطأ: {context.error}")

# ================== التشغيل ==================
def main():
    if BOT_TOKEN == "YOUR_BOT_TOKEN_HERE":
        print("⚠️ الرجاء وضع توكن البوت في المتغير BOT_TOKEN")
        print("📝 مثال: BOT_TOKEN = '123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11'")
        return

    try:
        # بناء التطبيق
        app = Application.builder().token(BOT_TOKEN).build()
        
        # إضافة المعالجات
        app.add_handler(CommandHandler("start", start))
        app.add_handler(CallbackQueryHandler(buttons))
        app.add_handler(MessageHandler(filters.PHOTO | filters.Document.IMAGE, handle_media))
        app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
        app.add_error_handler(error_handler)
        
        # معلومات التشغيل
        print("=" * 50)
        print("🤖 البوت يعمل بنجاح!")
        print("📱 توكن البوت: " + BOT_TOKEN[:10] + "...")
        print("📦 PIL متاحة: " + ("✅" if PIL_AVAILABLE else "❌"))
        print("=" * 50)
        print("اضغط Ctrl+C للإيقاف")
        print("=" * 50)
        
        # تشغيل البوت
        app.run_polling()
        
    except Exception as e:
        logger.error(f"فشل تشغيل البوت: {e}")
        print(f"❌ خطأ: {e}")
        print("\nحاول تشغيل هذه الأوامر:")
        print("pip install python-telegram-bot requests Pillow")

if __name__ == "__main__":
    main()