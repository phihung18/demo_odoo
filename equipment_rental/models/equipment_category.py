from odoo import models, fields, api

class EquipmentCategory(models.Model):
    _name = 'equipment.category'
    _description = 'Danh mục thiết bị'
    _order = 'name'

    name = fields.Char('Tên danh mục', required=True)
    description = fields.Text('Mô tả')
    equipment_count = fields.Integer('Số lượng thiết bị', compute='_compute_equipment_count')

    @api.depends('name')
    def _compute_equipment_count(self):
        for record in self:
            record.equipment_count = self.env['equipment.equipment'].search_count([
                ('category_id', '=', record.id)
            ])
