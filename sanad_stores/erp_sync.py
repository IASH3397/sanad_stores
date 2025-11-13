# # my_app/my_app/erp_sync.py
# import json
# import frappe
# import requests
# from frappe import _
# from frappe.utils import now_datetime

# # إعدادات: ضع هذه القيم في Site Config أو استخدم frappe.get_conf / System Settings
# DJANGO_API_URL = "http://127.0.0.1:8000/shop/products_api/new/"  # ضع هنا URL API الخاص بك
# DJANGO_API_TOKEN = None  # أو مفتاح API إذا كنت تستخدم

# # إذا كان هناك header مختلف، يمكنك تعديله أدناه.

# # الخريطة: كيف نحول حقول JSON إلى حقول Item
# def _build_item_doc_from_product(product):
#     """
#     product: dict كما يرجع من Django
#     """
#     # استخدم item_code = goods_sn (كما طلبت)
#     # item_name = product.get("goods_sn") or product.get("product_id") or product.get("id")
#     # item_code = product.get("name") or item_code
#     item_code = product.get("goods_sn") or product.get("product_id") or product.get("id")
#     item_name = product.get("name") or item_code

#     # بيانات مالية: valuation_rate أو standard_rate حسب إعداد Item لديك
#     valuation_rate = None
#     price = product.get("product_price")
#     if price is not None:
#         try:
#             valuation_rate = float(price)
#         except Exception:
#             valuation_rate = None

#     # بناء dict لعمل frappe.get_doc(...)
#     item_data = {
#         "doctype": "Item",
#         "item_code": item_code,
#         "item_name": item_name,
#         # Defaults
#         "item_group": "Products",
#         "stock_uom": "Nos",
#         # التخزين/المخزون: إذا لا تريد عنصر مخزني اجعل is_stock_item=0
#         "is_stock_item": 0,
#         # السعر (قد يكون field different, تأكد من اسم الحقل في Item لديك)
#         "valuation_rate": valuation_rate if valuation_rate is not None else 0.0,
#         # الحقول المخصصة (يجب أن تكون قد أنشأتها مسبقا)
#         "custom_product_old_price": product.get("product_old_price"),
#         "custom_product_url": product.get("product_url"),
#         "custom_product_id_": product.get("product_id"),
#         "custom_goods_sn": product.get("goods_sn"),
#         # إضافة وصف إذا وجد
#         "description": product.get("description") or ""
#     }

#     # إزالة المفاتيح التي قيمتها None لتجنّب أخطاء في frappe
#     item_data = {k: v for k, v in item_data.items() if v is not None}

#     return item_data


# def sync_new_products_from_django():
#     """
#     Main function to be scheduled every 5 minutes from hooks (cron).
#     - يستدعي JSON من DJANGO_API_URL
#     - لكل منتج: ينشئ Item جديد أو يحدث الموجود
#     """
#     frappe.logger().info("Starting sync_new_products_from_django at {}".format(now_datetime()))
#     headers = {"Content-Type": "application/json"}
#     if DJANGO_API_TOKEN:
#         # عدّل هذا لو كنت تستخدم Authorization: token api_key:api_secret
#         headers["Authorization"] = f"token {DJANGO_API_TOKEN}"

#     try:
#         resp = requests.get(DJANGO_API_URL, headers=headers, timeout=60)
#         resp.raise_for_status()
#         products = resp.json()
#         if not isinstance(products, list):
#             frappe.log_error(title="Sync New Products: Unexpected payload", message=str(products))
#             return

#     except Exception as e:
#         frappe.log_error(title="Sync New Products: Request failed", message=str(e))
#         return

#     created = 0
#     updated = 0
#     skipped = 0
#     errors = []

#     for p in products:
#         try:
#             # خريطة الحقول
#             item_payload = _build_item_doc_from_product(p)
#             item_code = item_payload.get("item_code")

#             # تحقق إن كان عنصر بنفس item_code موجود مسبقًا
#             existing = frappe.get_all("Item", filters={"item_code": item_code}, fields=["name", "item_code"])
#             if existing:
#                 # التحديث: جلب doc ثم تعديل الحقول المطلوبة ثم save
#                 item_doc = frappe.get_doc("Item", existing[0]["name"])
#                 # حدّث فقط الحقول التي في payload
#                 for k, v in item_payload.items():
#                     # تجاهل doctype و item_code و item_name لا تغيّر item_code إن أردت
#                     if k in ("doctype", "item_code"):
#                         continue
#                     setattr(item_doc, k, v)
#                 item_doc.save(ignore_permissions=True)
#                 updated += 1
#             else:
#                 # إنشاء عنصر جديد
#                 item_doc = frappe.get_doc(item_payload)
#                 # إن أردت جعل العناصر قابلة للبيع/stock اجعل is_stock_item = 1
#                 item_doc.insert(ignore_permissions=True)
#                 created += 1

#             # commit منفصل لكل عملية لتقليل أثر الفشل على البقية
#             frappe.db.commit()

#         except Exception as e:
#             frappe.log_error(title=f"Sync New Products: Error for {p.get('product_id') or p.get('goods_sn')}", message=str(e))
#             errors.append({"product": p, "error": str(e)})
#             # لا نوقف الحلقة، نكمل العناصر التالية
#             continue

#     # تسجيل النتيجة
#     frappe.logger().info(f"sync_new_products_from_django finished: created={created}, updated={updated}, skipped={skipped}, errors={len(errors)}")
#     if errors:
#         frappe.log_error(title="Sync New Products: Some errors", message=json.dumps(errors, default=str))


# # يمكن استدعاء هذه الدالة يدوياً بـ: bench execute 'my_app.my_app.erp_sync.sync_new_products_from_django'
# my_app/my_app/erp_sync.py
# import json
# import frappe
# import requests
# from frappe.utils import now_datetime

# # إعدادات: عدّل URL و Token حسب بيئتك
# # DJANGO_API_URL = "http://host.docker.internal:8000/shop/products_api/new/"  # إذا ERPNext داخل Docker
# DJANGO_API_URL = "http://host.docker.internal:8000/shop/products_api/new/"

# DJANGO_API_TOKEN = None  # أو مفتاح API إذا كان موجود

# def _build_item_doc_from_product(product):
#     """ تحويل dict من Django API إلى dict صالح لإنشاء Item في ERPNext """
#     item_code = product.get("goods_sn") or product.get("product_id") or str(product.get("id"))
#     item_name = product.get("name") or item_code
#     print("item_code   = ", item_code)
#     print("item_name   = ", item_name)

#     valuation_rate = 0.0
#     try:
#         price = product.get("product_price")
#         if price is not None:
#             valuation_rate = float(price)
#     except Exception:
#         pass

#     return {
#         "doctype": "Item",
#         "item_code": item_code,
#         "item_name": item_name,
#         "item_group": "Products",
#         "stock_uom": "Nos",
#         "is_stock_item": 0,
#         "valuation_rate": valuation_rate,
#         "custom_product_old_price": product.get("product_old_price"),
#         "custom_product_url": product.get("product_url"),
#         "custom_product_id_": product.get("product_id"),
#         "custom_goods_sn": product.get("goods_sn"),
#         "description": product.get("description") or ""
#     }

# def sync_new_products_from_django():
#     """ استدعاء API Django وإنشاء أو تحديث عناصر Item في ERPNext """
#     frappe.logger().info(f"Starting sync_new_products_from_django at {now_datetime()}")
#     headers = {"Content-Type": "application/json"}
#     if DJANGO_API_TOKEN:
#         headers["Authorization"] = f"token {DJANGO_API_TOKEN}"

#     try:
#         resp = requests.get(DJANGO_API_URL, headers=headers, timeout=60)
#         resp.raise_for_status()
#         products = resp.json()
#         if not isinstance(products, list):
#             frappe.log_error(title="Sync New Products: Unexpected payload", message=str(products))
#             return
#     except Exception as e:
#         frappe.log_error(title="Sync New Products: Request failed", message=str(e))
#         return

#     created, updated, errors = 0, 0, []

#     for p in products:
#         try:
#             print(json.dumps(products, indent=2))

#             item_payload = _build_item_doc_from_product(p)
#             item_code = item_payload.get("item_code")

#             existing = frappe.get_all("Item", filters={"item_code": item_code}, fields=["name"])
#             if existing:
#                 # تحديث موجود
#                 item_doc = frappe.get_doc("Item", existing[0]["name"])
#                 for k, v in item_payload.items():
#                     if k not in ("doctype", "item_code"):
#                         setattr(item_doc, k, v)
#                 item_doc.save(ignore_permissions=True)
#                 updated += 1
#             else:
#                 # إنشاء جديد
#                 item_doc = frappe.get_doc(item_payload)
#                 item_doc.insert(ignore_permissions=True)
#                 created += 1

#             frappe.db.commit()
#         except Exception as e:
#             frappe.log_error(title=f"Sync New Products: Error for {p.get('product_id')}", message=str(e))
#             errors.append({"product": p, "error": str(e)})
#             continue

#     frappe.logger().info(f"Sync finished: created={created}, updated={updated}, errors={len(errors)}")
#     if errors:
#         frappe.log_error(title="Sync New Products: Some errors", message=json.dumps(errors, default=str))
# # my_app/my_app/erp_sync.py
# import json
# import frappe
# import requests
# from frappe.utils import now_datetime

# # إعدادات API
# DJANGO_API_URL = "http://127.0.0.1:8000/shop/products_api/new/"
# DJANGO_API_TOKEN = None  # إذا لديك API Token ضع هنا

# def _build_item_doc_from_product(product):
#     """تحويل بيانات منتج Django إلى dict لإنشاء Item في ERPNext"""
#     item_code = product.get("goods_sn") or product.get("product_id") or str(product.get("id"))
#     item_name = product.get("name") or item_code

#     try:
#         valuation_rate = float(product.get("product_price", 0.0))
#     except Exception:
#         valuation_rate = 0.0

#     item_data = {
#         "doctype": "Item",
#         "item_code": item_code,
#         "item_name": item_name,
#         "item_group": "Products",
#         "stock_uom": "Nos",
#         "is_stock_item": 0,
#         "valuation_rate": valuation_rate,
#         "custom_product_old_price": product.get("product_old_price"),
#         "custom_product_url": product.get("product_url"),
#         "custom_product_id_": product.get("product_id"),
#         "custom_goods_sn": product.get("goods_sn"),
#         "description": product.get("description") or "",
#     }

#     # إزالة القيم None لتجنب مشاكل Frappe
#     return {k: v for k, v in item_data.items() if v is not None}

# def sync_new_products_from_django():
#     """مزامنة المنتجات الجديدة من Django إلى ERPNext"""
#     frappe.logger().info(f"[Sync] Start at {now_datetime()}")

#     headers = {"Content-Type": "application/json"}
#     if DJANGO_API_TOKEN:
#         headers["Authorization"] = f"Token {DJANGO_API_TOKEN}"

#     # استدعاء API
#     try:
#         resp = requests.get(DJANGO_API_URL, headers=headers, timeout=60)
#         resp.raise_for_status()
#         products = resp.json()
#         if not isinstance(products, list):
#             frappe.log_error(title="Sync New Products", message="Payload not a list")
#             return
#     except Exception as e:
#         frappe.log_error(title="Sync New Products: Request failed", message=str(e))
#         return

#     created, updated, errors = 0, 0, []

#     for product in products:
#         try:
#             item_payload = _build_item_doc_from_product(product)
#             item_code = item_payload["item_code"]

#             # تحقق من وجود العنصر مسبقاً
#             existing = frappe.get_all("Item", filters={"item_code": item_code}, fields=["name"])
#             if existing:
#                 # تحديث العنصر الحالي
#                 item_doc = frappe.get_doc("Item", existing[0]["name"])
#                 for k, v in item_payload.items():
#                     if k in ("doctype", "item_code"):
#                         continue
#                     setattr(item_doc, k, v)
#                 item_doc.save(ignore_permissions=True)
#                 updated += 1
#                 frappe.logger().info(f"[Sync] Updated Item: {item_code}")
#             else:
#                 # إنشاء عنصر جديد
#                 item_doc = frappe.get_doc(item_payload)
#                 item_doc.insert(ignore_permissions=True)
#                 created += 1
#                 frappe.logger().info(f"[Sync] Created Item: {item_code}")

#             frappe.db.commit()

#         except Exception as e:
#             frappe.log_error(title=f"Sync Error: {product.get('product_id')}", message=str(e))
#             errors.append({"product": product, "error": str(e)})

#     frappe.logger().info(f"[Sync Finished] Created={created}, Updated={updated}, Errors={len(errors)}")
#     if errors:
#         frappe.log_error(title="Sync New Products: Some errors", message=json.dumps(errors, default=str))

# # my_app/my_app/erp_sync.py
# import json
# import frappe
# import requests
# from frappe.utils import now_datetime

# # إعدادات API — عدّل القيم حسب بيئتك
# # إذا ERPNext داخل Docker وتريد الوصول إلى Django على المضيف استخدم host.docker.internal
# DJANGO_API_URL = "http://host.docker.internal:8000/shop/products_api/new/"
# # DJANGO_MARK_SYNC_URL = "http://127.0.0.1:8000/shop/products_api/mark_synced/"  # endpoint للتأكيـد بعد المعالجة
# DJANGO_MARK_SYNC_URL = "http://host.docker.internal:8000/shop/products_api/mark_synced/"  # endpoint للتأكيـد بعد المعالجة
# DJANGO_API_TOKEN = None  # إذا لديك API Token ضع هنا (أو "token key:secret" حسب الإعداد)
# # DJANGO_API_URL = "http://127.0.0.1:8000/shop/products_api/new/"
# def _build_item_doc_from_product(product):
#     """تحويل بيانات منتج Django إلى dict لإنشاء Item في ERPNext"""
#     item_code = product.get("goods_sn") or product.get("product_id") or str(product.get("id"))
#     item_name = product.get("name") or item_code

#     try:
#         valuation_rate = float(product.get("product_price", 0.0))
#     except Exception:
#         valuation_rate = 0.0

#     item_data = {
#         "doctype": "Products Orders",
#         "goods_sn": item_code,
#         "product_name": item_name,
#         "product_stock": 0,
#         "product_price": valuation_rate,
#         "product_old_price": product.get("product_old_price"),
#         "product_url": product.get("product_url"),
#         "product_id_": product.get("product_id"),
#         "description": product.get("description") or "",
#     }

#     # إزالة القيم None لتجنب مشاكل Frappe
#     return {k: v for k, v in item_data.items() if v is not None}


# def _post_mark_synced(product_ids, headers):
#     """إرسال تأكيد المزامنة إلى Django (mark_synced). يعالج الأخطاء ويكتب log)."""
#     if not product_ids:
#         return True

#     payload = {"product_ids": product_ids}
#     try:
#         resp = requests.post(DJANGO_MARK_SYNC_URL, headers=headers, json=payload, timeout=30)
#         resp.raise_for_status()
#         frappe.logger().info(f"[Sync] Marked {len(product_ids)} products as synced on Django.")
#         return True
#     except Exception as e:
#         frappe.log_error(title="Mark Synced Failed", message=f"Error: {e} | payload: {payload}")
#         frappe.logger().error(f"[Sync] Failed to mark synced on Django: {e}")
#         return False


# def sync_new_products_from_django():
#     """مزامنة المنتجات الجديدة من Django إلى ERPNext ثم إعلام Django بالمنتجات التي تمت معالجتها."""
#     frappe.logger().info(f"[Sync] Start at {now_datetime()}")

#     headers = {"Content-Type": "application/json"}
#     if DJANGO_API_TOKEN:
#         # إذا كنت تستخدم صيغة Token بسيطة:
#         headers["Authorization"] = f"Token {DJANGO_API_TOKEN}"
#         # أو لو تستخدم token key:secret فضع: headers["Authorization"] = f"token {DJANGO_API_TOKEN}"

#     # استدعاء API للحصول على المنتجات الجديدة (يجب أن يُرجع Django فقط المنتجات التي is_new=True)
#     try:
#         resp = requests.get(DJANGO_API_URL, headers=headers, timeout=60)
#         resp.raise_for_status()
#         products = resp.json()
#         if not isinstance(products, list):
#             frappe.log_error(title="Sync New Products", message="Payload not a list")
#             return
#     except Exception as e:
#         frappe.log_error(title="Sync New Products: Request failed", message=str(e))
#         return

#     # لا توجد منتجات للمعالجة
#     if not products:
#         frappe.logger().info("[Sync] No new products returned from Django.")
#         return

#     created, updated, errors = 0, 0, []
#     processed_ids = []  # سنجمع هنا الـ product ids التي نجحت المعالجة لها (للإبلاغ إلى Django)

#     for product in products:
#         # product متوقع أن يحتوي على حقل id أو product_id (نستخدم id إذا موجود)
#         product_id = product.get("id") or product.get("product_id")
#         try:
#             # بناء payload للـ Item
#             item_payload = _build_item_doc_from_product(product)
#             # item_code = item_payload["item_code"]
#             item_code = item_payload["goods_sn"]

#             # تحقق من وجود العنصر مسبقاً باستخدام item_code
#             # existing = frappe.get_all("Item", filters={"item_code": item_code}, fields=["name"])
#             existing = frappe.get_all("Products Orders", filters={"goods_sn": item_code}, fields=["name"])
#             if existing:
#                 # تحديث العنصر الحالي فقط إذا تغيّرت قيم مهمة (اختياري - هنا نقوم بالتحديث دائماً)
#                 # item_doc = frappe.get_doc("Item", existing[0]["name"])
#                 item_doc = frappe.get_doc("Products Orders", existing[0]["name"])
#                 for k, v in item_payload.items():
#                     if k in ("doctype", "item_code"):
#                         continue
#                     setattr(item_doc, k, v)
#                 item_doc.save(ignore_permissions=True)
#                 updated += 1
#                 frappe.logger().info(f"[Sync] Updated Item: {item_code}")
#             else:
#                 # إنشاء عنصر جديد
#                 item_doc = frappe.get_doc(item_payload)
#                 item_doc.insert(ignore_permissions=True)
#                 created += 1
#                 frappe.logger().info(f"[Sync] Created Item: {item_code}")

#             # commit لكل عنصر حتى نحافظ على البيانات عند حصول خطأ لاحقاً
#             frappe.db.commit()

#             # أضف المعرف إلى قائمة المعالجة الناجحة ليتم إخبار Django لاحقًا
#             if product_id:
#                 processed_ids.append(product_id)

#         except Exception as e:
#             # سجل الخطأ واستمر بالحلقة
#             frappe.log_error(title=f"Sync Error: {product_id}", message=str(e))
#             errors.append({"product": product, "error": str(e)})
#             # لا نوقف الحلقة، نكمل العناصر التالية
#             continue

#     # بعد الانتهاء: حاول إخبار Django عن المنتجات التي تمت معالجتها (mark_synced)
#     try:
#         ok = _post_mark_synced(processed_ids, headers)
#         if not ok:
#             frappe.logger().warning("[Sync] Mark synced endpoint failed; processed_ids saved in logs for retry.")
#     except Exception as e:
#         frappe.log_error(title="Post Mark Synced Failure", message=str(e))

#     frappe.logger().info(f"[Sync Finished] Created={created}, Updated={updated}, Errors={len(errors)}")
#     if errors:
#         frappe.log_error(title="Sync New Products: Some errors", message=json.dumps(errors, default=str))


# my_app/my_app/erp_sync.py
import json
import frappe
import requests
from frappe.utils import now_datetime

# إعدادات API — عدّل القيم حسب بيئتك
DJANGO_API_URL = "http://host.docker.internal:8000/shop/products_api/new/"
DJANGO_MARK_SYNC_URL = "http://host.docker.internal:8000/shop/products_api/mark_synced/"
DJANGO_API_TOKEN = None  # ضع قيمة إذا عندك توكن

# اسم DocType الذي تريد إنشاء/تحديث السجلات فيه
PRODUCTS_ORDERS_DOCTYPE = "Products Orders"  # تأكد أن اسم الـ DocType مطابق في ERPNext


def _build_product_order_doc_from_product(product):
    """
    تحويل بيانات منتج Django إلى dict لإنشاء / تحديث سجل في Products Orders.
    يتوقع أن يكون المنتج dict يحتوي على الحقول: product_id, goods_sn, name, description,
    product_stock, product_price, product_old_price, product_url, id
    """
    # قيمة التعريف الأساسية: product_id أو id أو goods_sn
    product_id = product.get("product_id") or str(product.get("id") or "")
    goods_sn = product.get("goods_sn") or ""
    product_name = product.get("name") or product.get("product_name") or product_id

    # تحويل الأرقام مع حماية من الأخطاء
    try:
        product_stock = int(product.get("product_stock")) if product.get("product_stock") not in (None, "") else 0
    except Exception:
        product_stock = 0

    try:
        product_price = float(product.get("product_price")) if product.get("product_price") not in (None, "") else 0.0
    except Exception:
        product_price = 0.0

    try:
        product_old_price = float(product.get("product_old_price")) if product.get("product_old_price") not in (None, "") else 0.0
    except Exception:
        product_old_price = 0.0

    # بناء dict للسجل
    doc = {
        "doctype": PRODUCTS_ORDERS_DOCTYPE,
        "product_id": product_id,
        "goods_sn": goods_sn,
        "product_name": product_name,
        "description": product.get("description") or "",
        "product_stock": product_stock,
        "product_price": product_price,
        "product_old_price": product_old_price,
        "product_url": product.get("product_url") or "",
    }

    # إزالة القيم الفارغة None
    return {k: v for k, v in doc.items() if v is not None}


def _post_mark_synced(product_ids, headers):
    """إرسال تأكيد المزامنة إلى Django (mark_synced). يعالج الأخطاء ويكتب log."""
    if not product_ids:
        return True

    payload = {"product_ids": product_ids}
    try:
        resp = requests.post(DJANGO_MARK_SYNC_URL, headers=headers, json=payload, timeout=30)
        resp.raise_for_status()
        frappe.logger().info(f"[Products Orders Sync] Marked {len(product_ids)} products as synced on Django.")
        return True
    except Exception as e:
        frappe.log_error(title="Mark Synced Failed (Products Orders)", message=f"Error: {e} | payload: {payload}")
        frappe.logger().error(f"[Products Orders Sync] Failed to mark synced on Django: {e}")
        return False


def sync_products_orders_from_django():
    """
    يجلب المنتجات من DJANGO_API_URL وينشئ/يحدث سجلات في DocType 'Products Orders'.
    ثم يحاول إعلام Django للمنتجات التي نجحت معالجتها.
    """
    frappe.logger().info(f"[Products Orders Sync] Start at {now_datetime()}")

    headers = {"Content-Type": "application/json"}
    if DJANGO_API_TOKEN:
        headers["Authorization"] = f"Token {DJANGO_API_TOKEN}"

    # استدعاء API
    try:
        resp = requests.get(DJANGO_API_URL, headers=headers, timeout=60)
        resp.raise_for_status()
        products = resp.json()
        if not isinstance(products, list):
            frappe.log_error(title="Products Orders Sync", message="Payload not a list")
            return
    except Exception as e:
        frappe.log_error(title="Products Orders Sync: Request failed", message=str(e))
        return

    if not products:
        frappe.logger().info("[Products Orders Sync] No new products returned from Django.")
        return

    created, updated, errors = 0, 0, []
    processed_ids = []

    for product in products:
        # product_id المرجعي للإبلاغ لاحقًا
        product_id_for_mark = product.get("id") or product.get("product_id")
        try:
            doc_payload = _build_product_order_doc_from_product(product)
            # حاول إيجاد سجل موجود بواسطة product_id أو goods_sn
            filters = []
            if doc_payload.get("product_id"):
                filters.append(["product_id", "=", doc_payload.get("product_id")])
            if doc_payload.get("goods_sn"):
                filters.append(["goods_sn", "=", doc_payload.get("goods_sn")])

            # إذا لم يكن لدينا أي مرجع للبحث استخدم اسم المنتج (نادر)
            if not filters:
                filters = [["product_name", "=", doc_payload.get("product_name")]]

            # ابحث (OR بين الشروط) — نجرّب product_id أولاً ثم goods_sn
            existing = []
            if doc_payload.get("product_id"):
                existing = frappe.get_all(PRODUCTS_ORDERS_DOCTYPE, filters={"product_id": doc_payload.get("product_id")}, fields=["name"])
            if not existing and doc_payload.get("goods_sn"):
                existing = frappe.get_all(PRODUCTS_ORDERS_DOCTYPE, filters={"goods_sn": doc_payload.get("goods_sn")}, fields=["name"])

            if existing:
                # تحديث السجل الحالي
                doc = frappe.get_doc(PRODUCTS_ORDERS_DOCTYPE, existing[0]["name"])
                for k, v in doc_payload.items():
                    if k in ("doctype",):
                        continue
                    setattr(doc, k, v)
                doc.save(ignore_permissions=True)
                updated += 1
                frappe.logger().info(f"[Products Orders Sync] Updated {PRODUCTS_ORDERS_DOCTYPE}: {doc.name}")
            else:
                # إنشاء سجل جديد
                doc = frappe.get_doc(doc_payload)
                doc.insert(ignore_permissions=True)
                created += 1
                frappe.logger().info(f"[Products Orders Sync] Created {PRODUCTS_ORDERS_DOCTYPE}: {doc.name}")

            frappe.db.commit()

            if product_id_for_mark:
                processed_ids.append(product_id_for_mark)

        except Exception as e:
            frappe.log_error(title=f"Products Orders Sync Error: {product_id_for_mark}", message=str(e))
            errors.append({"product": product, "error": str(e)})
            # استمر بالمنتجات الأخرى
            continue

    # إعلام Django بالـ processed_ids
    try:
        ok = _post_mark_synced(processed_ids, headers)
        if not ok:
            frappe.logger().warning("[Products Orders Sync] mark_synced endpoint failed; check logs for processed_ids.")
    except Exception as e:
        frappe.log_error(title="Products Orders Post Mark Synced Failure", message=str(e))

    frappe.logger().info(f"[Products Orders Sync Finished] Created={created}, Updated={updated}, Errors={len(errors)}")
    if errors:
        frappe.log_error(title="Products Orders Sync: Some errors", message=json.dumps(errors, default=str))















