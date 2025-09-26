import json
import os
import logging

# إعداد التسجيل
logger = logging.getLogger(__name__)

# تحميل إعدادات من ملف JSON واحد
def load_config():
    try:
        with open('config.json', 'r', encoding='utf-8') as f:
            data = json.load(f)
            logger.info("تم تحميل إعدادات config.json بنجاح")
            return data.get('languages', {}), data.get('print_settings', {})
    except FileNotFoundError:
        logger.error("ملف config.json غير موجود")
        return {}, {}
    except json.JSONDecodeError as e:
        logger.error(f"خطأ في قراءة ملف config.json: {e}")
        return {}, {}
    except Exception as e:
        logger.error(f"خطأ غير متوقع أثناء تحميل ملف config.json: {e}", exc_info=True)
        return {}, {}

# تحميل الإعدادات عند البدء
languages, print_settings = load_config()

# دالة لإعادة تحميل الإعدادات ديناميكياً
def reload_config():
    global languages, print_settings
    languages, print_settings = load_config()
    logger.info("تم إعادة تحميل الإعدادات بنجاح")