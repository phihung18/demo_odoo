from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class EquipmentRentalLine(models.Model):
    _name = 'equipment.rental.line'
    _description = 'Chi tiết mượn thiết bị'

    rental_id = fields.Many2one('equipment.rental', string='Phiếu mượn', 
                                required=True, ondelete='cascade')
    equipment_id = fields.Many2one('equipment.equipment', string='Thiết bị', 
                                   required=True, ondelete='restrict')
    
    # Số lượng
    quantity = fields.Integer('Số lượng mượn', required=True, default=1)
    available_quantity = fields.Integer('Số lượng có sẵn', 
                                       related='equipment_id.available_quantity')
    
    # Phụ kiện đi kèm
    accessory_ids = fields.Many2many('equipment.accessory', 
                                     'rental_line_accessory_rel',
                                     'rental_line_id', 'accessory_id',
                                     string='Phụ kiện đi kèm')
    accessory_note = fields.Text('Ghi chú phụ kiện',
                                 help='Mô tả chi tiết về phụ kiện đi kèm')
    
    # Thời gian và công suất
    planned_hours = fields.Float('Số giờ dự kiến', required=True)
    actual_hours = fields.Float('Số giờ thực tế', compute='_compute_actual_hours', store=True)
    capacity_used = fields.Float('Công suất sử dụng (%)', compute='_compute_capacity_used', store=True)
    efficiency = fields.Float('Hiệu suất (%)', compute='_compute_efficiency', store=True)
    
    # Trạng thái
    state = fields.Selection(related='rental_id.state', string='Trạng thái', store=True)
    
    # Hình ảnh riêng cho từng thiết bị
    image_before = fields.Binary('Hình ảnh trước')
    image_after = fields.Binary('Hình ảnh sau')
    
    # TÌNH TRẠNG THIẾT BỊ - Text field để tự nhập
    condition_before = fields.Text('Tình trạng khi mượn',
                                   help='Mô tả tình trạng thiết bị khi nhận (mới, tốt, có trầy xước...)')
    condition_after = fields.Text('Tình trạng khi trả',
                                  help='Mô tả tình trạng thiết bị khi trả lại')
    
    # Đánh giá thiết bị sau khi sử dụng
    rating = fields.Selection([
        ('1', '⭐'),
        ('2', '⭐⭐'),
        ('3', '⭐⭐⭐'),
        ('4', '⭐⭐⭐⭐'),
        ('5', '⭐⭐⭐⭐⭐'),
    ], string='Đánh giá thiết bị')
    note = fields.Text('Ghi chú')
    
    @api.depends('rental_id.actual_duration')
    def _compute_actual_hours(self):
        for record in self:
            record.actual_hours = record.rental_id.actual_duration if record.rental_id.actual_duration else 0.0
    
    @api.depends('planned_hours', 'actual_hours')
    def _compute_efficiency(self):
        """Tính hiệu suất sử dụng: planned/actual * 100"""
        for record in self:
            if record.actual_hours > 0:
                record.efficiency = (record.planned_hours / record.actual_hours) * 100
            else:
                record.efficiency = 0.0
    
    @api.depends('equipment_id.capacity_per_unit', 'actual_hours')
    def _compute_capacity_used(self):
        """Tính công suất đã sử dụng"""
        for record in self:
            if record.equipment_id.capacity_per_unit and record.actual_hours:
                # Công suất = (số giờ thực tế / 24) * công suất 1 ngày
                daily_usage = record.actual_hours / 24.0
                record.capacity_used = daily_usage * record.equipment_id.capacity_per_unit
            else:
                record.capacity_used = 0.0
    
    @api.constrains('quantity', 'equipment_id')
    def _check_quantity(self):
        """Kiểm tra số lượng hợp lệ"""
        for record in self:
            if record.quantity < 1:
                raise ValidationError(_('Số lượng mượn phải lớn hơn 0'))
            
            # Kiểm tra với số lượng có sẵn thay vì tổng số lượng
            if record.quantity > record.equipment_id.available_quantity:
                raise ValidationError(_(
                    'Số lượng mượn vượt quá số lượng có sẵn!\n'
                    'Thiết bị: %s\n'
                    'Có sẵn: %s\n'
                    'Yêu cầu: %s'
                ) % (
                    record.equipment_id.name,
                    record.equipment_id.available_quantity,
                    record.quantity
                ))
    
    @api.constrains('planned_hours')
    def _check_planned_hours(self):
        """Kiểm tra số giờ dự kiến hợp lệ"""
        for record in self:
            if record.planned_hours <= 0:
                raise ValidationError(_('Số giờ dự kiến phải lớn hơn 0'))
    
    @api.onchange('equipment_id')
    def _onchange_equipment_id(self):
        """Cập nhật thông tin khi chọn thiết bị"""
        if self.equipment_id:
            # Tự động điền số giờ dự kiến từ thời gian mượn
            if self.rental_id.planned_duration:
                self.planned_hours = self.rental_id.planned_duration
            
            # Cảnh báo nếu thiết bị không có sẵn
            if self.equipment_id.available_quantity <= 0:
                return {
                    'warning': {
                        'title': _('Cảnh báo'),
                        'message': _('Thiết bị "%s" hiện không có sẵn!') % self.equipment_id.name
                    }
                }
    
    def name_get(self):
        """Hiển thị tên dòng thiết bị"""
        result = []
        for record in self:
            name = '%s - %s (%s)' % (
                record.rental_id.name,
                record.equipment_id.name,
                record.quantity
            )
            result.append((record.id, name))
        return result