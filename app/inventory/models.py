"""Local stock masters and immutable ledger. Quantities and GBP use 10⁻⁶ integers."""
from app import db


class Identity(db.Model):
    __tablename__ = "inventory_identity"
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(24), nullable=False, unique=True)
    kind = db.Column(db.String(12), nullable=False)


class Manufacturing(db.Model):
    __tablename__ = "inventory_manufacturing"
    item_id = db.Column(db.Integer, db.ForeignKey("inventory_item.id"), primary_key=True)
    manufacturing = db.Column(db.JSON, nullable=False)


class WorkshopChoice(db.Model):
    __tablename__ = "inventory_choice"
    __table_args__ = (db.UniqueConstraint("field", "normalized", name="uq_inventory_choice"),)
    id = db.Column(db.Integer, primary_key=True)
    field = db.Column(db.String(40), nullable=False)
    label = db.Column(db.String(100), nullable=False)
    normalized = db.Column(db.String(300), nullable=False)
    active = db.Column(db.Boolean, nullable=False, default=True)


class Item(db.Model):
    profile = db.Column(db.JSON(none_as_null=True))
    configuration = db.relationship(Manufacturing, uselist=False, cascade="all, delete-orphan", lazy="joined")

    @property
    def manufacturing(self):
        return self.configuration.manufacturing if self.configuration else None

    @manufacturing.setter
    def manufacturing(self, value):
        if not self.configuration:
            self.configuration = Manufacturing()
        self.configuration.manufacturing = value

    @property
    def needs_recreating(self):
        return self.kind == 'manufactured' and not (self.manufacturing or {}).get('runs')

    @property
    def tracks_minimum(self):
        return (self.manufacturing or {}).get('maintain', True)

    __tablename__ = "inventory_item"
    id = db.Column(db.Integer, db.ForeignKey("inventory_identity.id"), primary_key=True)
    identity = db.relationship(Identity, lazy="joined")
    kind = db.Column(db.String(12), nullable=False, index=True)
    name = db.Column(db.String(160), nullable=False)
    category = db.Column(db.String(100), nullable=False, default="")
    description = db.Column(db.Text, nullable=False, default="")
    specification = db.Column(db.String(250), nullable=False, default="")
    filament_type = db.Column(db.String(100), nullable=False, default="")
    filament_colour = db.Column(db.String(100), nullable=False, default="")
    spool_grams = db.Column(db.BigInteger)
    sheet_length = db.Column(db.BigInteger)
    sheet_width = db.Column(db.BigInteger)
    sheet_thickness = db.Column(db.BigInteger)
    unit = db.Column(db.String(8), nullable=False)
    pack_qty = db.Column(db.BigInteger)
    pack_unit = db.Column(db.String(8))
    pack_price = db.Column(db.BigInteger)
    supplier = db.Column(db.String(160), nullable=False, default="")
    supplier_sku = db.Column(db.String(100), nullable=False, default="")
    supplier_url = db.Column(db.String(500), nullable=False, default="")
    minimum = db.Column(db.BigInteger, nullable=False, default=0)
    reorder = db.Column(db.BigInteger)
    yield_qty = db.Column(db.Integer)
    default_location_id = db.Column(db.Integer, db.ForeignKey("inventory_location.id"))
    image = db.deferred(db.Column(db.LargeBinary))
    active = db.Column(db.Boolean, nullable=False, default=True)
    version = db.Column(db.Integer, nullable=False, default=1)
    materials = db.relationship("RecipeMaterial", foreign_keys="RecipeMaterial.component_id",
                                order_by="RecipeMaterial.id", cascade="all, delete-orphan")


class Location(db.Model):
    __tablename__ = "inventory_location"
    id = db.Column(db.Integer, db.ForeignKey("inventory_identity.id"), primary_key=True)
    identity = db.relationship(Identity, lazy="joined")
    name = db.Column(db.String(160), nullable=False)
    description = db.Column(db.Text, nullable=False, default="")
    parent_id = db.Column(db.Integer, db.ForeignKey("inventory_location.id"))
    parent = db.relationship("Location", remote_side=[id])
    active = db.Column(db.Boolean, nullable=False, default=True)
    version = db.Column(db.Integer, nullable=False, default=1)


class RecipeMaterial(db.Model):
    __tablename__ = "inventory_recipe_material"
    id = db.Column(db.Integer, primary_key=True)
    component_id = db.Column(db.Integer, db.ForeignKey("inventory_item.id"), nullable=False)
    material_id = db.Column(db.Integer, db.ForeignKey("inventory_item.id"), nullable=False)
    material = db.relationship(Item, foreign_keys=[material_id])
    qty = db.Column(db.BigInteger, nullable=False)
    unit = db.Column(db.String(8), nullable=False)
    __table_args__ = (db.UniqueConstraint("component_id", "material_id"), db.CheckConstraint("qty > 0"))


class ProductionBatch(db.Model):
    """Reserved manufacturing identity; planning never creates stock."""
    __tablename__ = "inventory_production_batch"
    id = db.Column(db.Integer, primary_key=True)
    component_id = db.Column(db.Integer, db.ForeignKey("inventory_item.id"), nullable=False, index=True)
    component = db.relationship(Item)
    sequence = db.Column(db.Integer, nullable=False)
    code = db.Column(db.String(64), nullable=False, unique=True)
    planned_good = db.Column(db.Integer, nullable=False)
    run_snapshot = db.Column(db.JSON(none_as_null=True))
    planned_recipe = db.Column(db.Text, nullable=False)
    allocation_id = db.Column(db.String(32), nullable=False)
    allocation_ordinal = db.Column(db.Integer, nullable=False)
    status = db.Column(db.String(16), nullable=False, default="planned")
    accepted_good = db.Column(db.Integer)
    failed_qty = db.Column(db.Integer)
    receipt_id = db.Column(db.String(32), db.ForeignKey("inventory_transaction.id"), unique=True)
    created_at = db.Column(db.DateTime, nullable=False)
    __table_args__ = (db.UniqueConstraint("component_id", "sequence"),
                      db.UniqueConstraint("allocation_id", "allocation_ordinal"),
                      db.CheckConstraint("sequence > 0"), db.CheckConstraint("planned_good > 0"))


class CostingSettings(db.Model):
    __tablename__ = "inventory_costing_settings"
    id = db.Column(db.Integer, primary_key=True)
    document = db.Column(db.Text, nullable=False)
    version = db.Column(db.Integer, nullable=False, default=1)


class MachineLog(db.Model):
    __tablename__ = "inventory_machine_log"
    id = db.Column(db.Integer, primary_key=True)
    asset_code = db.Column(db.String(32), nullable=False, index=True)
    recorded = db.Column(db.DateTime, nullable=False)
    hours = db.Column(db.String(32))
    note = db.Column(db.Text, nullable=False)


class Equipment(db.Model):
    asset_code = db.Column(db.String(32))
    nozzle_mm = db.Column(db.String(32))
    hourly_rate = db.Column(db.String(32))

    @property
    def methods(self):
        configured = [name.strip() for name in (self.category or '').split(',') if name.strip()]
        if configured:
            return configured
        # The original equipment seeds have a blank category. Match exact models
        # only, keeping ancillary devices out of the printer and cutter lists.
        model = (self.make_model or self.name or '').strip().casefold()
        if model in {'bambu lab x2d', 'bambu lab p1s', 'bambu x2d', 'bambu p1s', 'x2d', 'p1s'}:
            return ['3D Printing']
        if model == 'epson ecotank et-8550':
            return ['Paper Printing']
        if model == 'co2 laser cutter':
            return ['Laser Cutting', 'Laser Engraving']
        return ['Other']

    def supports_saved_method(self, method):
        # Earlier releases exposed every uncategorised machine under Other.
        return method in self.methods or (method == 'Other' and not (self.category or '').strip())

    @property
    def label(self):
        return ' · '.join(dict.fromkeys(filter(None, [self.name, self.make_model, self.profile,
            self.asset_code, f'{self.nozzle_mm} mm nozzle' if self.nozzle_mm else None])))

    __tablename__ = "inventory_equipment"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(160), nullable=False)
    category = db.Column(db.String(100), nullable=False, default="")
    make_model = db.Column(db.String(160), nullable=False, default="")
    profile = db.Column(db.String(160), nullable=False, default="")
    watts = db.Column(db.String(32))
    source = db.Column(db.String(24), nullable=False, default="estimated")
    notes = db.Column(db.Text, nullable=False, default="")
    active = db.Column(db.Boolean, nullable=False, default=True)
    version = db.Column(db.Integer, nullable=False, default=1)


class BomScenario(db.Model):
    __tablename__ = "inventory_bom_scenario"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(160), nullable=False)
    document = db.Column(db.Text, nullable=False)
    version = db.Column(db.Integer, nullable=False, default=1)
    product_id = db.Column(db.Integer, db.ForeignKey("product.id"))
    variant_sku = db.Column(db.String(191))


class ProductCostingProfile(db.Model):
    """Current per-sellable planning assumptions; inventory lines remain in the product BOM."""
    __tablename__ = "inventory_product_costing_profile"
    product_id = db.Column(db.Integer, db.ForeignKey("product.id"), primary_key=True)
    sku = db.Column(db.String(191), primary_key=True)
    document = db.Column(db.Text, nullable=False)


class Transaction(db.Model):
    __tablename__ = "inventory_transaction"
    id = db.Column(db.String(32), primary_key=True)
    kind = db.Column(db.String(24), nullable=False)
    item_id = db.Column(db.Integer, db.ForeignKey("inventory_item.id"), nullable=False)
    item = db.relationship(Item, lazy="joined")
    actor = db.Column(db.String(160), nullable=False)
    actor_label = db.Column(db.String(160), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, index=True)
    reason = db.Column(db.String(400), nullable=False)
    details = db.Column(db.Text, nullable=False)
    request_hash = db.Column(db.String(64), nullable=False)
    reverses_id = db.Column(db.String(32), db.ForeignKey("inventory_transaction.id"), unique=True)
    moves = db.relationship("Movement", order_by="Movement.id", lazy="selectin")
    cost = db.Column(db.BigInteger)
    __table_args__ = (db.Index("ix_inventory_transaction_item_kind", "item_id", "kind"),)


class Movement(db.Model):
    __tablename__ = "inventory_movement"
    id = db.Column(db.Integer, primary_key=True)
    transaction_id = db.Column(db.String(32), db.ForeignKey("inventory_transaction.id"), nullable=False)
    item_id = db.Column(db.Integer, db.ForeignKey("inventory_item.id"), nullable=False)
    batch_id = db.Column(db.Integer, db.ForeignKey("inventory_production_batch.id"), index=True)
    item = db.relationship(Item, lazy="joined")
    location_id = db.Column(db.Integer, db.ForeignKey("inventory_location.id"), nullable=False)
    location = db.relationship(Location, lazy="joined")
    qty = db.Column(db.BigInteger, nullable=False)
    unit = db.Column(db.String(8), nullable=False)
    kind = db.Column(db.String(24), nullable=False)
    cost = db.Column(db.BigInteger)
    __table_args__ = (db.CheckConstraint("qty != 0"),
                      db.Index("ix_inventory_movement_balance", "item_id", "location_id"),
                      db.Index("ix_inventory_movement_transaction", "transaction_id"))


class WorkshopHistory(db.Model):
    __tablename__ = 'inventory_workshop_history'
    __table_args__ = (db.Index('ix_workshop_item_history', 'item_id', 'id'),)
    id = db.Column(db.Integer, primary_key=True)
    item_id = db.Column(db.Integer, db.ForeignKey('inventory_item.id'), nullable=False)
    kind = db.Column(db.String(16), nullable=False)
    recorded = db.Column(db.DateTime, nullable=False)
    details = db.Column(db.JSON, nullable=False)
    request_key = db.Column(db.String(32), nullable=False, unique=True)


class MaterialPreset(db.Model):
    __tablename__ = 'inventory_material_preset'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(160), nullable=False)
    normalized = db.Column(db.String(500), nullable=False, unique=True)
    version = db.Column(db.Integer, nullable=False, default=1)
    active = db.Column(db.Boolean, nullable=False, default=True)
    defaults = db.Column(db.JSON, nullable=False)


class WorkshopAttachment(db.Model):
    __tablename__ = 'inventory_attachment'
    id = db.Column(db.Integer, primary_key=True)
    item_id = db.Column(db.Integer, db.ForeignKey('inventory_item.id'))
    preset_id = db.Column(db.Integer, db.ForeignKey('inventory_material_preset.id'))
    slot = db.Column(db.Integer, nullable=False)
    filename = db.Column(db.String(160), nullable=False)
    content = db.deferred(db.Column(db.LargeBinary, nullable=False))
    __table_args__ = (
        db.CheckConstraint('(item_id IS NULL) != (preset_id IS NULL)'),
        db.CheckConstraint('slot IN (1, 2)'),
        db.UniqueConstraint('item_id', 'slot'),
        db.UniqueConstraint('preset_id', 'slot'),
    )
