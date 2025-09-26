from config import print_settings, languages
from utils import format_number, get_column_anchors
import win32con
import win32ui
import logging

# إعداد التسجيل
logger = logging.getLogger(__name__)

def print_receipt(data, calculate_only=False, hDC=None, theme='default', language='ar'):
    if theme not in print_settings:
        logger.warning(f"الثيم {theme} غير موجود، يتم استخدام الثيم الافتراضي")
        theme = 'default'

    if language not in languages:
        logger.warning(f"اللغة {language} غير موجودة، يتم استخدام اللغة الافتراضية 'ar'")
        language = 'ar'

    lang_dict = languages[language]
    direction = lang_dict.get('direction', 'ltr')
    theme_config = print_settings[theme]
    page_width_pixels = theme_config['page_width_pixels']
    center_x = theme_config['center_x']
    margin = theme_config['margin']
    line_spacing = theme_config['line_spacing']
    y_offset_default = theme_config['y_offset_default']
    bottom_margin = theme_config['bottom_margin']
    extra_bottom_feed_pixels = theme_config['extra_bottom_feed_pixels']
    font_config = theme_config['fonts']
    columns_order = theme_config['columns_order']
    columns = theme_config['columns']
    col_anchors = get_column_anchors(page_width_pixels, margin, columns, columns_order, direction)

    # --- آلية التحقق من الإجماليات ---
    # حساب الإجمالي الفرعي بناءً على المنتجات
    calculated_subtotal = sum(
        (item.get('quantite', 0) * item.get('prixUnitaire', 0) - item.get('remise', 0))
        for item in data.get('articlesVendus', [])
    )
    
    # حساب الإجمالي الكلي بناءً على الفرعي المحسوب والتكاليف الإضافية
    remise_vente = data.get('remiseVente', 0)
    frais_livraison = data.get('fraisLivraison', 0)
    frais_travail = data.get('fraisTravail', 0)
    calculated_grand_total = calculated_subtotal - remise_vente + frais_livraison + frais_travail

    # جلب القيم المرسلة من الواجهة
    received_subtotal = data.get('sousTotal', 0)  # استخدمت 'sousTotal' بناءً على print-receipt.js
    received_grand_total = data.get('total', 0)   # استخدمت 'total' بناءً على print-receipt.js

    # التحقق من التناقض (مع هامش خطأ صغير للدقة العائمة)
    tolerance = 0.01
    if abs(calculated_subtotal - received_subtotal) > tolerance:
        logger.error(f"تناقض في الإجمالي الفرعي: المحسوب = {calculated_subtotal}, المرسل = {received_subtotal}")

    if abs(calculated_grand_total - received_grand_total) > tolerance:
        logger.error(f"تناقض في الإجمالي الكلي: المحسوب = {calculated_grand_total}, المرسل = {received_grand_total}")

    # --- حساب الارتفاع ---
    y_pos = margin
    def draw(height):
        nonlocal y_pos
        y_pos += height + line_spacing

    draw(40)
    for _ in data.get('companyInfo', []): draw(30)
    draw(25)
    if data.get('numeroRecu'): draw(45)
    if data.get('transactionTimestamp') or data.get('date'): draw(35)
    if data.get('nomClient'): draw(35)
    if 'estCredit' in data: draw(35)
    y_pos += 10 + line_spacing
    draw(25)
    draw(35); draw(20)
    for _ in data.get('articlesVendus', []): draw(35)
    draw(25); draw(30); draw(35)
    if data.get('remiseVente', 0) > 0: draw(35)
    if data.get('fraisLivraison', 0) > 0: draw(35)
    if data.get('fraisTravail', 0) > 0: draw(35)
    draw(45)
    if data.get('remaining', 0) > 0: draw(35)
    draw(25); draw(60)
    # إضافة المسافة المتبقية مع نقطة واحدة في النهاية
    y_pos += extra_bottom_feed_pixels
    draw(font_config['small']['height'])  # ارتفاع النقطة الواحدة
    y_pos += bottom_margin

    if calculate_only:
        return y_pos + margin

    # --- الطباعة الفعلية ---
    fonts = {key: win32ui.CreateFont(val) for key, val in font_config.items()}
    y_pos = margin

    def draw_centered_text(text, font, y_offset=y_offset_default):
        nonlocal y_pos
        hDC.SelectObject(font)
        hDC.SetTextAlign(win32con.TA_CENTER)
        hDC.TextOut(int(center_x), y_pos, text)
        y_pos += y_offset + line_spacing

    def draw_line_separator(y_offset=25):
        nonlocal y_pos
        hDC.MoveTo((margin, y_pos))
        hDC.LineTo((page_width_pixels - margin, y_pos))
        y_pos += y_offset + line_spacing

    def draw_two_column_text(label_key, value, font, y_offset=y_offset_default):
        nonlocal y_pos
        hDC.SelectObject(font)
        label_align = win32con.TA_RIGHT if direction == 'rtl' else win32con.TA_LEFT
        value_align = win32con.TA_LEFT if direction == 'rtl' else win32con.TA_RIGHT
        label_x = page_width_pixels - margin if direction == 'rtl' else margin
        value_x = margin if direction == 'rtl' else page_width_pixels - margin
        hDC.SetTextAlign(label_align)
        hDC.TextOut(label_x, y_pos, f"{lang_dict.get(label_key, label_key)}")
        hDC.SetTextAlign(value_align)
        hDC.TextOut(value_x, y_pos, str(value))
        y_pos += y_offset + line_spacing

    def draw_dots_to_fill_space():
        nonlocal y_pos
        y_pos += extra_bottom_feed_pixels  # إضافة المسافة الكاملة
        hDC.SelectObject(fonts["small"])
        hDC.SetTextAlign(win32con.TA_CENTER)
        hDC.TextOut(int(center_x), y_pos, ".")  # طباعة نقطة واحدة
        y_pos += font_config['small']['height'] + line_spacing

    company_name = data.get('companyName', 'مؤسسة بوطويل لبيع مواد البناء')
    company_info = data.get('companyInfo', ["العنوان: جيجل، الشقفة، مزوارة", "الهاتف: 0660091466"])
    draw_centered_text(company_name, fonts["title"])
    for line in company_info:
        draw_centered_text(line, fonts["small"], y_offset=30)
    draw_line_separator()
    if data.get('numeroRecu'):
        draw_two_column_text('receipt_number', data.get('numeroRecu', ''), fonts["normal"], y_offset=45)
    timestamp = data.get('transactionTimestamp', data.get('date'))
    if timestamp:
        draw_two_column_text('date', timestamp, fonts["normal"])
    if data.get('nomClient'):
        draw_two_column_text('client', data.get('nomClient', ''), fonts["normal"])
    if 'estCredit' in data:
        sale_type = lang_dict.get('credit', 'كريدي') if data.get('estCredit') else lang_dict.get('cash', 'نقدي')
        draw_two_column_text('sale_type', sale_type, fonts["normal"])
    y_pos += 10 + line_spacing
    draw_line_separator()

    # --- طباعة رأس الجدول ---
    hDC.SelectObject(fonts["normal_bold"])
    for col_key in columns_order:
        anchor = col_anchors[col_key]
        hDC.SetTextAlign(anchor['ta'])
        hDC.TextOut(int(anchor['x']), y_pos, lang_dict[col_key])

    y_pos += y_offset_default + line_spacing
    draw_line_separator(y_offset=20)

    # --- طباعة العناصر ---
    for item in data.get('articlesVendus', []):
        hDC.SelectObject(fonts["normal"])
        anchor = col_anchors['product']
        hDC.SetTextAlign(anchor['ta'])
        hDC.TextOut(int(anchor['x']), y_pos, str(item.get('nomProduit', '')))
        anchor = col_anchors['quantity']
        hDC.SetTextAlign(anchor['ta'])
        hDC.TextOut(int(anchor['x']), y_pos, f"{int(item.get('quantite', 0)):,}")
        anchor = col_anchors['price']
        hDC.SetTextAlign(anchor['ta'])
        hDC.TextOut(int(anchor['x']), y_pos, format_number(item.get('prixUnitaire', 0)))
        anchor = col_anchors['total']
        hDC.SetTextAlign(anchor['ta'])
        hDC.TextOut(int(anchor['x']), y_pos, format_number(item.get('total', 0)))
        y_pos += y_offset_default + line_spacing

    draw_line_separator(y_offset=25)
    draw_two_column_text('subtotal', format_number(data.get('sousTotal', 0)), fonts["normal"], y_offset=30)
    if data.get('remiseVente', 0) > 0:
        draw_two_column_text('discount', format_number(data.get('remiseVente', 0)), fonts["normal"])
    if data.get('fraisLivraison', 0) > 0:
        draw_two_column_text('delivery_cost', format_number(data.get('fraisLivraison', 0)), fonts["normal"])
    if data.get('fraisTravail', 0) > 0:
        draw_two_column_text('labor_cost', format_number(data.get('fraisTravail', 0)), fonts["normal"])
    draw_two_column_text('grand_total', format_number(data.get('total', 0)), fonts["normal_bold"], y_offset=45)
    if data.get('remaining', 0) > 0:
        draw_two_column_text('remaining', format_number(data.get('remaining', 0)), fonts["normal_bold"])
    draw_line_separator()
    draw_centered_text(lang_dict.get('thanks', 'Thank you for your business'), fonts["small"], y_offset=60)
    draw_dots_to_fill_space()  # إضافة نقطة واحدة بعد المسافة

def print_debt_invoices(data, calculate_only=False, hDC=None, theme='default', language='ar'):
    if theme not in print_settings:
        logger.warning(f"الثيم {theme} غير موجود، يتم استخدام الثيم الافتراضي")
        theme = 'default'

    if language not in languages:
        logger.warning(f"اللغة {language} غير موجودة، يتم استخدام اللغة الافتراضية 'ar'")
        language = 'ar'

    lang_dict = languages[language]
    direction = lang_dict.get('direction', 'ltr')
    theme_config = print_settings[theme]
    page_width_pixels = theme_config['page_width_pixels']
    center_x = theme_config['center_x']
    margin = theme_config['margin']
    line_spacing = theme_config['line_spacing']
    y_offset_default = theme_config['y_offset_default']
    bottom_margin = theme_config['bottom_margin']
    extra_bottom_feed_pixels = theme_config['extra_bottom_feed_pixels']
    font_config = theme_config['fonts']
    columns_order = theme_config['debt_columns_order']
    columns = theme_config['debt_columns']
    col_anchors = get_column_anchors(page_width_pixels, margin, columns, columns_order, direction)
    is_summary = data.get('type') == 'debt_summary'
    invoices_list = data.get('invoices', [])

    y_pos = margin
    def draw(height):
        nonlocal y_pos
        y_pos += height + line_spacing

    # --- حساب الارتفاع ---
    draw(40)
    for _ in data.get('companyInfo', []): draw(30)
    draw(25)
    if data.get('clientName'): draw(45)
    if data.get('printDate'): draw(35)
    draw(15); draw(30)
    for invoice in invoices_list:
        draw(35)
        draw(35)
        if invoice.get('delivery_price', 0) > 0: draw(35)
        if invoice.get('labor_cost', 0) > 0: draw(35)
        draw(35); draw(35)
        if not is_summary:
            draw(15); draw(20)
            for _ in invoice.get('items', []): draw(35)
            draw(25)
            y_pos += 20 + line_spacing
            draw(30)
    draw(25)
    total_labor_cost = sum(inv.get('labor_cost', 0) for inv in invoices_list)
    total_delivery_cost = sum(inv.get('delivery_price', 0) for inv in invoices_list)
    if total_labor_cost > 0: draw(35)
    if total_delivery_cost > 0: draw(35)
    draw(45); draw(60)
    # إضافة المسافة المتبقية مع نقطة واحدة في النهاية
    y_pos += extra_bottom_feed_pixels
    draw(font_config['small']['height'])  # ارتفاع النقطة الواحدة
    y_pos += bottom_margin

    if calculate_only:
        return y_pos + margin

    # --- الطباعة الفعلية ---
    fonts = {key: win32ui.CreateFont(val) for key, val in font_config.items()}
    y_pos = margin

    def draw_centered_text(text, font, y_offset=y_offset_default):
        nonlocal y_pos
        hDC.SelectObject(font)
        hDC.SetTextAlign(win32con.TA_CENTER)
        hDC.TextOut(int(center_x), y_pos, text)
        y_pos += y_offset + line_spacing

    def draw_line_separator(y_offset=25):
        nonlocal y_pos
        hDC.MoveTo((margin, y_pos))
        hDC.LineTo((page_width_pixels - margin, y_pos))
        y_pos += y_offset + line_spacing

    def draw_two_column_text(label_key, value, font, y_offset=y_offset_default):
        nonlocal y_pos
        hDC.SelectObject(font)
        label_align = win32con.TA_RIGHT if direction == 'rtl' else win32con.TA_LEFT
        value_align = win32con.TA_LEFT if direction == 'rtl' else win32con.TA_RIGHT
        label_x = page_width_pixels - margin if direction == 'rtl' else margin
        value_x = margin if direction == 'rtl' else page_width_pixels - margin
        hDC.SetTextAlign(label_align)
        hDC.TextOut(label_x, y_pos, f"{lang_dict.get(label_key, label_key)}")
        hDC.SetTextAlign(value_align)
        hDC.TextOut(value_x, y_pos, str(value))
        y_pos += y_offset + line_spacing

    def draw_dots_to_fill_space():
        nonlocal y_pos
        y_pos += extra_bottom_feed_pixels  # إضافة المسافة الكاملة
        hDC.SelectObject(fonts["small"])
        hDC.SetTextAlign(win32con.TA_CENTER)
        hDC.TextOut(int(center_x), y_pos, ".")  # طباعة نقطة واحدة
        y_pos += font_config['small']['height'] + line_spacing

    company_name = data.get('companyName', 'مؤسسة بوطويل')
    company_info = data.get('companyInfo', [])
    draw_centered_text(company_name, fonts["title"])
    for line in company_info:
        draw_centered_text(line, fonts["small"], y_offset=30)
    draw_line_separator()
    if data.get('clientName'):
        draw_two_column_text('client', data.get('clientName', ''), fonts["normal_bold"], y_offset=45)
    if data.get('printDate'):
        draw_two_column_text('date', data.get('printDate', ''), fonts["normal"])
    draw_line_separator()

    if is_summary:
        draw_centered_text(lang_dict.get('debt_summary', 'Debt Summary'), fonts["title"], y_offset=45)
        draw_centered_text(lang_dict.get('currency_note', '(Amounts in Algerian Dinar)'), fonts["small"], y_offset=30)
        for invoice in invoices_list:
            draw_two_column_text('receipt_number', invoice.get('sale_id', 'N/A'), fonts["normal_bold"])
            draw_two_column_text('date', invoice.get('date', 'N/A'), fonts["normal"])
            if invoice.get('delivery_price', 0) > 0:
                draw_two_column_text('delivery_cost', format_number(invoice.get('delivery_price', 0)), fonts["normal"])
            if invoice.get('labor_cost', 0) > 0:
                draw_two_column_text('labor_cost', format_number(invoice.get('labor_cost', 0)), fonts["normal"])
            draw_two_column_text('grand_total', format_number(invoice.get('total', 0)), fonts["normal"])
            draw_two_column_text('remaining', format_number(invoice.get('remaining', 0)), fonts["normal_bold"], y_offset=40)
            draw_line_separator()
    else:
        draw_centered_text(lang_dict.get('debt_invoices', 'Debt Invoices'), fonts["title"], y_offset=45)
        draw_centered_text(lang_dict.get('currency_note', '(Amounts in Algerian Dinar)'), fonts["small"], y_offset=30)
        for invoice in invoices_list:
            draw_centered_text(f"{lang_dict.get('receipt_number', 'Receipt Number')}: {invoice.get('sale_id', 'N/A')}", fonts["normal_bold"])
            draw_two_column_text('date', invoice.get('date', 'N/A'), fonts["normal"])
            draw_line_separator(y_offset=15)

            hDC.SelectObject(fonts["normal_bold"])
            for col_key in columns_order:
                anchor = col_anchors[col_key]
                hDC.SetTextAlign(anchor['ta'])
                hDC.TextOut(int(anchor['x']), y_pos, lang_dict[col_key])

            y_pos += y_offset_default + line_spacing
            draw_line_separator(y_offset=20)
            for product in invoice.get('items', []):
                hDC.SelectObject(fonts["normal"])
                anchor = col_anchors['product']
                hDC.SetTextAlign(anchor['ta'])
                hDC.TextOut(int(anchor['x']), y_pos, str(product.get('product_name', '')))
                anchor = col_anchors['quantity']
                hDC.SetTextAlign(anchor['ta'])
                hDC.TextOut(int(anchor['x']), y_pos, f"{int(product.get('quantity', 0)):,}")
                anchor = col_anchors['price']
                hDC.SetTextAlign(anchor['ta'])
                hDC.TextOut(int(anchor['x']), y_pos, format_number(product.get('unit_price', 0)))
                anchor = col_anchors['total']
                hDC.SetTextAlign(anchor['ta'])
                hDC.TextOut(int(anchor['x']), y_pos, format_number(product.get('total_price', 0)))
                y_pos += y_offset_default + line_spacing
            draw_line_separator()
            if invoice.get('delivery_price', 0) > 0:
                draw_two_column_text('delivery_cost', format_number(invoice.get('delivery_price', 0)), fonts["normal"])
            if invoice.get('labor_cost', 0) > 0:
                draw_two_column_text('labor_cost', format_number(invoice.get('labor_cost', 0)), fonts["normal"])
            draw_two_column_text('grand_total', format_number(invoice.get('total', 0)), fonts["normal_bold"])
            draw_two_column_text('remaining', format_number(invoice.get('remaining', 0)), fonts["normal_bold"])
            y_pos += 20 + line_spacing
            draw_line_separator(y_offset=30)

    total_invoices_amount = sum(inv.get('total', 0) for inv in invoices_list)
    total_labor_cost = sum(inv.get('labor_cost', 0) for inv in invoices_list)
    total_delivery_cost = sum(inv.get('delivery_price', 0) for inv in invoices_list)
    draw_line_separator()
    y_pos += 10 + line_spacing
    draw_two_column_text('grand_total', format_number(total_invoices_amount), fonts["normal_bold"])
    if total_labor_cost > 0:
        draw_two_column_text('labor_cost', format_number(total_labor_cost), fonts["normal"])
    if total_delivery_cost > 0:
        draw_two_column_text('delivery_cost', format_number(total_delivery_cost), fonts["normal"])
    y_pos += 15 + line_spacing
    draw_two_column_text('remaining', format_number(data.get('totalRemaining', 0)), fonts["title"], y_offset=45)
    draw_centered_text(lang_dict.get('thanks', 'Thank you for your business'), fonts["small"], y_offset=60)
    draw_dots_to_fill_space()  # إضافة نقطة واحدة بعد المسافة