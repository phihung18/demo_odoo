from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class EquipmentRental(models.Model):
    _name = 'equipment.rental'
    _description = 'Phiếu mượn thiết bị'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'date_requested desc'

    name = fields.Char('Số phiếu', required=True, copy=False, readonly=True, 
                       default=lambda self: _('New'), tracking=True)
    
    # Thông tin người mượn
    user_id = fields.Many2one('res.users', string='Người mượn', required=True, 
                              default=lambda self: self.env.user, tracking=True)
    employee_id = fields.Many2one('hr.employee', string='Nhân viên', 
                                   compute='_compute_employee_id', store=True)
    department_id = fields.Many2one('hr.department', string='Phòng ban', 
                                    related='employee_id.department_id', store=True)
    
    # Mục đích mượn
    project_id = fields.Many2one('project.project', string='Dự án')
    purpose = fields.Text('Mục đích mượn', required=True, tracking=True)
    
    # Thời gian
    date_requested = fields.Datetime('Ngày yêu cầu', required=True, 
                                     default=fields.Datetime.now, tracking=True)
    date_from = fields.Datetime('Thời gian bắt đầu', required=True, tracking=True)
    date_to = fields.Datetime('Thời gian dự kiến trả', required=True, tracking=True)
    date_returned = fields.Datetime('Thời gian trả thực tế', tracking=True)
    
    # Tính toán
    planned_duration = fields.Float('Thời gian dự kiến (giờ)', 
                                   compute='_compute_duration', store=True)
    actual_duration = fields.Float('Thời gian thực tế (giờ)', 
                                   compute='_compute_duration', store=True)
    is_late = fields.Boolean('Trả trễ', compute='_compute_late_status', store=True)
    late_hours = fields.Float('Số giờ trễ', compute='_compute_late_status', store=True)
    
    # Chi tiết thiết bị
    rental_line_ids = fields.One2many('equipment.rental.line', 'rental_id', 
                                      string='Thiết bị mượn', required=True)
    
    # Hình ảnh
    image_before = fields.Binary('Hình ảnh trước khi mượn')
    image_after = fields.Binary('Hình ảnh sau khi trả')
    
    # Ghi chú
    note_before = fields.Text('Ghi chú khi mượn')
    note_after = fields.Text('Ghi chú khi trả')
    
    # Trạng thái
    state = fields.Selection([
        ('draft', 'Nháp'),
        ('confirmed', 'Đã xác nhận'),
        ('ongoing', 'Đang mượn'),
        ('returned', 'Đã trả'),
        ('cancelled', 'Đã hủy')
    ], string='Trạng thái', default='draft', required=True, tracking=True)
    
    # Người phê duyệt
    approved_by = fields.Many2one('res.users', string='Người phê duyệt', tracking=True)
    approved_date = fields.Datetime('Ngày phê duyệt', tracking=True)
    
    @api.depends('user_id')
    def _compute_employee_id(self):
        for record in self:
            record.employee_id = self.env['hr.employee'].search([
                ('user_id', '=', record.user_id.id)
            ], limit=1)
    
    @api.depends('date_from', 'date_to', 'date_returned')
    def _compute_duration(self):
        for record in self:
            if record.date_from and record.date_to:
                delta = record.date_to - record.date_from
                record.planned_duration = delta.total_seconds() / 3600
            else:
                record.planned_duration = 0.0
            
            if record.date_from and record.date_returned:
                delta = record.date_returned - record.date_from
                record.actual_duration = delta.total_seconds() / 3600
            else:
                record.actual_duration = 0.0
    
    @api.depends('date_to', 'date_returned', 'state')
    def _compute_late_status(self):
        for record in self:
            if record.state == 'returned' and record.date_returned and record.date_to:
                if record.date_returned > record.date_to:
                    record.is_late = True
                    delta = record.date_returned - record.date_to
                    record.late_hours = delta.total_seconds() / 3600
                else:
                    record.is_late = False
                    record.late_hours = 0.0
            else:
                record.is_late = False
                record.late_hours = 0.0
    
    @api.model
    def create(self, vals):
        if vals.get('name', _('New')) == _('New'):
            vals['name'] = self.env['ir.sequence'].next_by_code('equipment.rental') or _('New')
        return super(EquipmentRental, self).create(vals)
    
    def action_confirm(self):
        for record in self:
            # Kiểm tra số lượng thiết bị có sẵn
            for line in record.rental_line_ids:
                if line.equipment_id.available_quantity < line.quantity:
                    raise ValidationError(_(
                        'Thiết bị %s không đủ số lượng. '
                        'Có sẵn: %s, Yêu cầu: %s'
                    ) % (line.equipment_id.name, 
                         line.equipment_id.available_quantity, 
                         line.quantity))
            
            record.write({
                'state': 'confirmed',
                'approved_by': self.env.user.id,
                'approved_date': fields.Datetime.now()
            })
    
    def action_start_rental(self):
        self.write({'state': 'ongoing'})
    
    def action_return(self):
        self.write({
            'state': 'returned',
            'date_returned': fields.Datetime.now()
        })
    
    def action_cancel(self):
        self.write({'state': 'cancelled'})
    
    def action_print_receipt(self):
        return self.env.ref('equipment_rental.action_report_rental_receipt').report_action(self)