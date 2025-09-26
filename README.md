# API Documentation for Printing Service

This documentation provides a comprehensive overview of the APIs available in the Flask-based printing service application. The application is designed to handle print requests, retrieve lists of printers, themes, and languages, with support for Arabic and right-to-left (RTL) printing. The application runs on port 53210 and uses JSON for communication.

## Overview
- **Port**: 53210
- **Base URL**: `http://127.0.0.1:53210` (default, runs on localhost)
- **Data Format**: JSON
- **Request Methods**: POST (for printing), GET (for retrieving data)
- **Supported Languages**: Defined in `config.json` (default: Arabic `ar`)
- **Themes**: Defined in `config.json` (default: `default`)

## Endpoints

### 1. **Send Print Request**
- **Endpoint**: `/print`
- **Method**: POST
- **Description**: Sends a print request to a specified printer based on the print type (receipt or debt invoices) with support for themes and languages. Optional fields (e.g., client name, date) will only be printed if provided; otherwise, they are skipped to adapt the layout dynamically.
- **Request Structure**:
  ```json
  {
    "printer_name": "printer_name",
    "type": "receipt | debt_summary | debt_invoices",
    "theme": "theme_name",
    "language": "language_code",
    "companyName": "company_name",
    "companyInfo": ["info_line_1", "info_line_2"],
    /* data specific to print type */
    /* e.g., for receipt: */
    "numeroRecu": "receipt_number",
    "transactionTimestamp": "transaction_date",
    "nomClient": "client_name",
    "estCredit": true | false,
    "sousTotal": 1000.00,
    "remiseVente": 50.00,
    "fraisLivraison": 100.00,
    "fraisTravail": 200.00,
    "total": 1250.00,
    "remaining": 500.00,
    "articlesVendus": [
      {
        "nomProduit": "product_name",
        "quantite": 10,
        "prixUnitaire": 100.00,
        "remise": 0.00,
        "total": 1000.00
      }
    ]
    /* e.g., for debt: */
    /* "clientName": "client_name", */
    /* "printDate": "print_date", */
    /* "totalRemaining": 5000.00, */
    /* "invoices": [ ... ] */
  }
  ```
  - **Required Fields**:
    - `printer_name`: Name of the printer (retrieved from `/printers`).
    - `type`: Print type (`receipt` for receipts, `debt_summary` or `debt_invoices` for debt invoices).
  - **Optional Fields**:
    - `theme`: Theme name (default: `default`).
    - `language`: Language code (default: `ar`).
    - `companyName`: Company name (default: "مؤسسة بوطويل لبيع مواد البناء").
    - `companyInfo`: List of company information (default: ["العنوان: جيجل، الشقفة، مزوارة", "الهاتف: 0660091466"]).
  - **Data Specific to Print Type** (all optional; only printed if present):
    - **For Receipts (`receipt`)**:
      ```json
      "numeroRecu": "receipt_number",
      "transactionTimestamp": "transaction_date",  // or "date"
      "nomClient": "client_name",
      "estCredit": true | false,
      "sousTotal": 1000.00,
      "remiseVente": 50.00,
      "fraisLivraison": 100.00,
      "fraisTravail": 200.00,
      "total": 1250.00,
      "remaining": 500.00,
      "articlesVendus": [
        {
          "nomProduit": "product_name",
          "quantite": 10,
          "prixUnitaire": 100.00,
          "remise": 0.00,
          "total": 1000.00
        }
      ]
      ```
    - **For Debt Invoices (`debt_summary` or `debt_invoices`)**:
      ```json
      "clientName": "client_name",
      "printDate": "print_date",
      "totalRemaining": 5000.00,
      "invoices": [
        {
          "sale_id": "sale_id",
          "date": "invoice_date",
          "total": 1000.00,
          "delivery_price": 100.00,
          "labor_cost": 50.00,
          "remaining": 500.00,
          "items": [ /* for debt_invoices only */
            {
              "product_name": "product_name",
              "quantity": 5,
              "unit_price": 100.00,
              "total_price": 500.00
            }
          ]
        }
      ]
      ```
- **Responses**:
  - **Success (200)**:
    ```json
    {
      "status": "تم الإرسال للطباعة بنجاح"
    }
    ```
  - **Error (400)**:
    - Non-JSON request: `{"error": "الطلب يجب أن يكون بصيغة JSON"}`
    - Missing printer name: `{"error": "يجب تحديد اسم الطابعة (printer_name) في الطلب."}`
    - Unsupported print type: `{"error": "نوع الطباعة غير مدعوم."}`
  - **Error (500)**:
    - Printer connection error: `{"error": "Error message"}`
    - Unexpected error: `{"error": "حدث خطأ غير متوقع: Error message"}`
- **Notes**:
  - Totals (subtotal and grand total) are validated in `print_receipt` to ensure consistency.
  - All errors are logged in `printer_service.log`.

### 2. **Retrieve List of Printers**
- **Endpoint**: `/printers`
- **Method**: GET
- **Description**: Returns a list of installed printer names in the system.
- **Responses**:
  - **Success (200)**:
    ```json
    {
      "printers": ["Printer1", "Printer2", ...]
    }
    ```
    Or if no printers are found:
    ```json
    {
      "printers": [],
      "message": "لم يتم العثور على طابعات."
    }
    ```
  - **Error (500)**:
    ```json
    {
      "error": "فشل في جلب قائمة الطابعات: Error message"
    }
    ```
- **Notes**:
  - Relies on the `win32print` library to enumerate printers.
  - Operation is logged in `printer_service.log`.

### 3. **Retrieve List of Themes**
- **Endpoint**: `/themes`
- **Method**: GET
- **Description**: Returns a list of available themes from `config.json`.
- **Responses**:
  - **Success (200)**:
    ```json
    {
      "themes": ["default", "theme1", "theme2", ...]
    }
    ```
    Or if no themes are found:
    ```json
    {
      "themes": [],
      "message": "لم يتم العثور على ثيمات."
    }
    ```
  - **Error (500)**:
    ```json
    {
      "error": "فشل في جلب قائمة الثيمات: Error message"
    }
    ```
- **Notes**:
  - Configuration is dynamically reloaded using `reload_config`.

### 4. **Retrieve List of Languages**
- **Endpoint**: `/languages`
- **Method**: GET
- **Description**: Returns a list of available languages from `config.json`.
- **Responses**:
  - **Success (200)**:
    ```json
    {
      "languages": ["ar", "en", ...]
    }
    ```
    Or if no languages are found:
    ```json
    {
      "languages": [],
      "message": "لم يتم العثور على لغات."
    }
    ```
  - **Error (500)**:
    ```json
    {
      "error": "فشل في جلب قائمة اللغات: Error message"
    }
    ```
- **Notes**:
  - Configuration is dynamically reloaded using `reload_config`.

## Configuration File (`config.json`)
The `config.json` file contains settings for printing and languages. Example structure:
```json
{
  "languages": {
    "ar": {
      "direction": "rtl",
      "receipt_number": "رقم الإيصال",
      "date": "التاريخ",
      "client": "العميل",
      "sale_type": "نوع البيع",
      "credit": "كريدي",
      "cash": "نقدي",
      "subtotal": "الإجمالي الفرعي",
      "discount": "الخصم",
      "delivery_cost": "تكلفة التوصيل",
      "labor_cost": "تكلفة العمل",
      "grand_total": "الإجمالي الكلي",
      "remaining": "المتبقي",
      "thanks": "شكراً لكم",
      "debt_summary": "ملخص الديون",
      "debt_invoices": "فواتير الديون",
      "currency_note": "(المبالغ بالدينار الجزائري)",
      "product": "المنتج",
      "quantity": "الكمية",
      "price": "السعر",
      "total": "الإجمالي"
    }
  },
  "print_settings": {
    "default": {
      "page_width_pixels": 576,
      "center_x": 288,
      "margin": 20,
      "line_spacing": 5,
      "y_offset_default": 25,
      "bottom_margin": 50,
      "extra_bottom_feed_pixels": 100,
      "fonts": {
        "title": {"name": "Arial", "height": 40, "weight": 700},
        "normal": {"name": "Arial", "height": 30, "weight": 400},
        "normal_bold": {"name": "Arial", "height": 30, "weight": 700},
        "small": {"name": "Arial", "height": 25, "weight": 400}
      },
      "columns": {
        "product": {"width_percent": 40, "align": "right", "offset": 0},
        "quantity": {"width_percent": 15, "align": "center", "offset": 0},
        "price": {"width_percent": 25, "align": "center", "offset": 0},
        "total": {"width_percent": 20, "align": "center", "offset": 0}
      },
      "columns_order": ["product", "quantity", "price", "total"],
      "debt_columns": {
        "product": {"width_percent": 40, "align": "right", "offset": 0},
        "quantity": {"width_percent": 15, "align": "center", "offset": 0},
        "price": {"width_percent": 25, "align": "center", "offset": 0},
        "total": {"width_percent": 20, "align": "center", "offset": 0}
      },
      "debt_columns_order": ["product", "quantity", "price", "total"]
    }
  }
}
```

## Additional Notes
- **Logging**: All operations and errors are logged in `printer_service.log` with daily rotation (up to 30 days).
- **Dependencies**: The application relies on `win32print` and `win32ui` libraries for printing on Windows.
- **Security**: The application runs on `0.0.0.0:53210` by default, making it accessible over the network. Ensure proper security measures in production environments.
- **Language Support**: Supports right-to-left (RTL) printing for languages like Arabic, with dynamic column alignment based on language direction.
- **Configuration Reload**: The `config.json` file is dynamically reloaded when requesting themes or languages.
- **Number Formatting**: Numbers are formatted with commas as thousand separators (e.g., 1,000 or 1,000.50).

## Usage Examples
### Print Receipt Request
```bash
curl -X POST http://127.0.0.1:53210/print \
-H "Content-Type: application/json" \
-d '{
  "printer_name": "PrinterName",
  "type": "receipt",
  "theme": "default",
  "language": "ar",
  "companyName": "مؤسسة بوطويل",
  "companyInfo": ["العنوان: جيجل، الشقفة، مزوارة", "الهاتف: 0660091466"],
  "numeroRecu": "12345",
  "transactionTimestamp": "2025-09-26",
  "nomClient": "محمد علي",
  "estCredit": true,
  "sousTotal": 1000.00,
  "remiseVente": 50.00,
  "fraisLivraison": 100.00,
  "fraisTravail": 200.00,
  "total": 1250.00,
  "remaining": 500.00,
  "articlesVendus": [
    {
      "nomProduit": "أسمنت",
      "quantite": 10,
      "prixUnitaire": 100.00,
      "remise": 0.00,
      "total": 1000.00
    }
  ]
}'
```

### Retrieve Printer List
```bash
curl http://127.0.0.1:53210/printers
```

### Retrieve Theme List
```bash
curl http://127.0.0.1:53210/themes
```

### Retrieve Language List
```bash
curl http://127.0.0.1:53210/languages
``` 