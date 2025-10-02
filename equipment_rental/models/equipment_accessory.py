from odoo import models, fields, api

class EquipmentAccessory(models.Model):
    _name = 'equipment.accessory'
    _description = 'Phụ kiện thiết bị'

    name = fields.Char('Tên phụ kiện', required=True)
    code = fields.Char('Mã phụ kiện')
    description = fields.Text('Mô tả')
    quantity = fields.Integer('Số lượng')
    equipment_ids = fields.Many2many('equipment.equipment', string='Thiết bị liên quan')