from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

class Equipment(models.Model):
    _name = 'equipment.equipment'
    _description = 'Thiết bị'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'name'

    name = fields.Char('Tên thiết bị', required=True, tracking=True)
    code = fields.Char('Mã thiết bị', required=True, copy=False, tracking=True)
    category_id = fields.Many2one('equipment.category', string='Danh mục', tracking=True)
    description = fields.Text('Mô tả')
    
    # Số lượng và công suất
    total_quantity = fields.Integer('Tổng số lượng', required=True, default=1, tracking=True)
    available_quantity = fields.Integer('Số lượng có sẵn', compute='_compute_available_quantity', store=True)
    
    # Công suất (capacity)
    capacity_per_unit = fields.Float('Công suất/đơn vị (việc/ngày)', default=10.0, 
                                     help='Ví dụ: 1 máy chạy 24h = 10 việc')
    capacity_unit = fields.Char('Đơn vị công suất', default='việc/ngày')
    min_rental_hours = fields.Float('Số giờ tối thiểu mượn', default=8.0)
    
    # Trạng thái
    state = fields.Selection([
        ('available', 'Sẵn sàng'),
        ('partial', 'Một phần đang mượn'),
        ('unavailable', 'Hết'),
        ('maintenance', 'Bảo trì')
    ], string='Trạng thái', compute='_compute_state', store=True, tracking=True)
    
    # Hình ảnh
    image = fields.Binary('Hình ảnh thiết bị')
    
    # Thông tin bổ sung
    serial_number = fields.Char('Số serial')
    purchase_date = fields.Date('Ngày mua')
    warranty_date = fields.Date('Hạn bảo hành')
    
    # Phụ kiện
    accessory_ids = fields.Many2many('equipment.accessory', string='Phụ kiện đi kèm')
    
    # Lịch sử mượn
    rental_line_ids = fields.One2many('equipment.rental.line', 'equipment_id', string='Lịch sử mượn')
    rental_count = fields.Integer('Số lần mượn', compute='_compute_rental_count')
    
    # Thống kê
    total_rental_hours = fields.Float('Tổng giờ mượn', compute='_compute_statistics')
    average_rental_duration = fields.Float('Thời gian mượn TB (giờ)', compute='_compute_statistics')
    
    @api.depends('total_quantity', 'rental_line_ids.quantity', 'rental_line_ids.state')
    def _compute_available_quantity(self):
        for record in self:
            rented_qty = sum(record.rental_line_ids.filtered(
                lambda l: l.state in ['draft', 'confirmed', 'ongoing']
            ).mapped('quantity'))
            record.available_quantity = record.total_quantity - rented_qty
    
    @api.depends('available_quantity', 'total_quantity')
    def _compute_state(self):
        for record in self:
            if record.available_quantity == record.total_quantity:
                record.state = 'available'
            elif record.available_quantity > 0:
                record.state = 'partial'
            else:
                record.state = 'unavailable'
    
    def _compute_rental_count(self):
        for record in self:
            record.rental_count = len(record.rental_line_ids)
    
    def _compute_statistics(self):
        for record in self:
            completed_rentals = record.rental_line_ids.filtered(lambda l: l.state == 'returned')
            record.total_rental_hours = sum(completed_rentals.mapped('actual_hours'))
            record.average_rental_duration = (
                record.total_rental_hours / len(completed_rentals) 
                if completed_rentals else 0.0
            )
    
    @api.constrains('total_quantity')
    def _check_total_quantity(self):
        for record in self:
            if record.total_quantity < 1:
                raise ValidationError(_('Số lượng thiết bị phải lớn hơn 0'))
