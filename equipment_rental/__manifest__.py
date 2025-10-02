{
    'name': 'Equipment Rental Management',
    'version': '17.0.1.0.0',
    'category': 'Operations',
    'summary': 'Quản lý mượn/trả thiết bị và phụ kiện',
    'description': """
        Module quản lý mượn/trả thiết bị:
        - Quản lý thiết bị và phụ kiện kèm theo
        - Theo dõi người mượn, thời gian, dự án/hợp đồng
        - Quản lý công suất và số lượng thiết bị
        - Hình ảnh trước/sau khi mượn/trả
        - Báo cáo và phân tích chi tiết
        - In giấy ký nhận PDF
    """,
    'author': 'Your Company',
    'depends': ['base', 'hr', 'project', 'mail'],
    'data': [
        'security/equipment_rental_security.xml',
        'security/ir.model.access.csv',
        'views/equipment_views.xml',
        'views/equipment_rental_views.xml',
        'views/equipment_accessory_views.xml',
        'views/equipment_category_views.xml',
        'report/rental_receipt_template.xml',
        'report/rental_reports.xml',
        'data/equipment_rental_data.xml',
        'views/menu_views.xml',
    ],
    'demo': [],
    'installable': True,
    'application': True,
    'auto_install': False,
    'license': 'LGPL-3',
}
