from flask import Flask, request, jsonify
from flask_cors import CORS
import logging
from logging.handlers import TimedRotatingFileHandler
import json
import pywintypes
import os

from utils import calculate_and_print
from print_functions import print_receipt, print_debt_invoices
from printers import list_printers
from config import print_settings, reload_config, languages

# --- إعداد نظام التسجيل (Logging) ---
log_handler = TimedRotatingFileHandler(
    filename='printer_service.log', when='D', interval=1, backupCount=30, encoding='utf-8'
)
log_handler.setLevel(logging.INFO)
log_formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
log_handler.setFormatter(log_formatter)
logger = logging.getLogger()
logger.setLevel(logging.INFO)
logger.addHandler(log_handler)

# --- تهيئة خادم Flask ---
app = Flask(__name__)
CORS(app)

# تسجيل بدء تحميل التطبيق
logger.info("تحميل تطبيق Flask...")
logger.info(f"مسار ملف app.py: {os.path.abspath(__file__)}")

@app.route('/print', methods=['POST'])
def handle_print_request():
    if not request.is_json:
        logger.warning("طلب الطباعة ليس بصيغة JSON")
        return jsonify({"error": "الطلب يجب أن يكون بصيغة JSON"}), 400
    
    data = request.get_json()
    logger.info("="*30)
    logger.info("تم استلام طلب طباعة جديد بالبيانات التالية:")
    logger.info(json.dumps(data, indent=2, ensure_ascii=False))
    
    printer_name = data.get('printer_name')
    if not printer_name:
        logger.warning("لم يتم تحديد اسم الطابعة في الطلب.")
        return jsonify({"error": "يجب تحديد اسم الطابعة (printer_name) في الطلب."}), 400
    
    theme = data.get('theme', 'default')
    if theme not in print_settings:
        logger.warning(f"الثيم {theme} غير موجود، يتم استخدام الثيم الافتراضي")
        theme = 'default'

    language = data.get('language', 'ar')
    if language not in languages:
        logger.warning(f"اللغة {language} غير موجودة، يتم استخدام اللغة الافتراضية 'ar'")
        language = 'ar'

    try:
        print_type = data.get('type', 'receipt')
        if print_type == 'receipt':
            calculate_and_print(data, print_receipt, "فاتورة بيع", printer_name, theme=theme, language=language)
        elif print_type in ['debt_summary', 'debt_invoices']:
            data['type'] = print_type
            calculate_and_print(data, print_debt_invoices, "فاتورة ديون", printer_name, theme=theme, language=language)
        else:
            logger.warning(f"نوع طباعة غير معروف: {print_type}")
            return jsonify({"error": "نوع الطباعة غير مدعوم."}), 400

        logger.info("تم إرسال البيانات إلى الطابعة بنجاح.")
        return jsonify({"status": "تم الإرسال للطباعة بنجاح"}), 200
        
    except (ConnectionError, pywintypes.error) as e:
        logger.error(f"خطأ في الاتصال بالطابعة أو إعداداتها: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500
    except Exception as e:
        logger.error(f"حدث خطأ فادح أثناء عملية الطباعة: {e}", exc_info=True)
        return jsonify({"error": f"حدث خطأ غير متوقع: {e}"}), 500

@app.route('/printers', methods=['GET'])
def get_printers():
    logger.info("تلقي طلب لجلب قائمة الطابعات")
    try:
        printers = list_printers()
        if not printers:
            logger.warning("لم يتم العثور على طابعات.")
            return jsonify({"printers": [], "message": "لم يتم العثور على طابعات."}), 200
        
        logger.info(f"تم جلب {len(printers)} طابعة: {printers}")
        return jsonify({"printers": printers}), 200
    except Exception as e:
        logger.error(f"خطأ أثناء جلب قائمة الطابعات: {e}", exc_info=True)
        return jsonify({"error": f"فشل في جلب قائمة الطابعات: {str(e)}"}), 500

@app.route('/themes', methods=['GET'])
def get_themes():
    logger.info("تلقي طلب لجلب قائمة الثيمات")
    try:
        reload_config()
        themes_list = list(print_settings.keys())
        if not themes_list:
            logger.warning("لم يتم العثور على ثيمات.")
            return jsonify({"themes": [], "message": "لم يتم العثور على ثيمات."}), 200
        
        logger.info(f"تم جلب {len(themes_list)} ثيم: {themes_list}")
        return jsonify({"themes": themes_list}), 200
    except Exception as e:
        logger.error(f"خطأ أثناء جلب قائمة الثيمات: {e}", exc_info=True)
        return jsonify({"error": f"فشل في جلب قائمة الثيمات: {str(e)}"}), 500

@app.route('/languages', methods=['GET'])
def get_languages():
    logger.info("تلقي طلب لجلب قائمة اللغات")
    try:
        reload_config()
        languages_list = list(languages.keys())
        if not languages_list:
            logger.warning("لم يتم العثور على لغات.")
            return jsonify({"languages": [], "message": "لم يتم العثور على لغات."}), 200
        
        logger.info(f"تم جلب {len(languages_list)} لغة: {languages_list}")
        return jsonify({"languages": languages_list}), 200
    except Exception as e:
        logger.error(f"خطأ أثناء جلب قائمة اللغات: {e}", exc_info=True)
        return jsonify({"error": f"فشل في جلب قائمة اللغات: {str(e)}"}), 500

if __name__ == '__main__':
    port = 53210
    logger.info(f"خادم الطباعة بدأ العمل على http://127.0.0.1:{port}")
    app.run(host='0.0.0.0', port=port, debug=False, threaded=False)