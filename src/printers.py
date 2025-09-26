import win32print
import logging

# إعداد التسجيل
logger = logging.getLogger(__name__)

def list_printers():
    """
    يسرد جميع الطابعات المثبتة في Windows.
    يعيد قائمة بأسماء الطابعات.
    """
    logger.info("بدء جلب قائمة الطابعات")
    try:
        printers = win32print.EnumPrinters(2)
        if not printers:
            logger.warning("لم يتم العثور على طابعات")
            return []
        
        printer_list = [printer[2] for printer in printers]
        logger.info(f"تم العثور على {len(printer_list)} طابعة: {printer_list}")
        return printer_list
    except Exception as e:
        logger.error(f"خطأ أثناء جلب قائمة الطابعات: {e}", exc_info=True)
        return []