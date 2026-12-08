"""Initial schema: users, customers, services, resources, appointments.

Revision ID: 0001
Revises:
"""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def _id() -> sa.Column:
    return sa.Column("id", sa.Integer, sa.Identity(always=True), primary_key=True)


def _created_at(name: str = "created_at") -> sa.Column:
    return sa.Column(
        name, sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
    )


def upgrade() -> None:
    """Create every table, constraint and index."""
    # btree_gist lets one GiST index combine "=" on resource_id with "&&" on time ranges.
    op.execute("CREATE EXTENSION IF NOT EXISTS btree_gist")

    op.create_table(
        "users",
        _id(),
        sa.Column("username", sa.String(50), nullable=False),
        sa.Column("email", sa.String(254), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("role", sa.String(20), nullable=False),
        _created_at(),
        sa.CheckConstraint("role IN ('admin', 'staff')", name="ck_users_role"),
    )
    op.execute("CREATE UNIQUE INDEX uq_users_username ON users (lower(username))")
    op.execute("CREATE UNIQUE INDEX uq_users_email ON users (lower(email))")

    op.create_table(
        "customers",
        _id(),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("email", sa.String(254), nullable=True),
        sa.Column("phone", sa.String(20), nullable=True),
        _created_at(),
        sa.CheckConstraint(
            "email IS NOT NULL OR phone IS NOT NULL", name="ck_customers_contact"
        ),
    )
    op.execute("CREATE UNIQUE INDEX uq_customers_email ON customers (lower(email))")

    op.create_table(
        "services",
        _id(),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("duration_minutes", sa.Integer, nullable=False),
        sa.Column("active", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.CheckConstraint(
            "duration_minutes BETWEEN 5 AND 480", name="ck_services_duration"
        ),
    )
    op.execute("CREATE UNIQUE INDEX uq_services_name ON services (lower(name))")

    op.create_table(
        "resources",
        _id(),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("active", sa.Boolean, nullable=False, server_default=sa.true()),
    )
    op.execute("CREATE UNIQUE INDEX uq_resources_name ON resources (lower(name))")

    op.create_table(
        "appointments",
        _id(),
        sa.Column(
            "customer_id",
            sa.Integer,
            sa.ForeignKey("customers.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "service_id",
            sa.Integer,
            sa.ForeignKey("services.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "resource_id",
            sa.Integer,
            sa.ForeignKey("resources.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "created_by",
            sa.Integer,
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("start_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("end_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "status", sa.String(20), nullable=False, server_default="confirmed"
        ),
        _created_at(),
        _created_at("updated_at"),
        sa.CheckConstraint("end_time > start_time", name="ck_appointments_interval"),
        sa.CheckConstraint(
            "status IN ('confirmed', 'cancelled')", name="ck_appointments_status"
        ),
    )
    op.create_index("ix_appointments_start_time", "appointments", ["start_time"])
    op.create_index("ix_appointments_customer_id", "appointments", ["customer_id"])

    # BR-04 / NFR-REL-02: no two confirmed appointments of one resource may overlap.
    # '[)' makes the ranges half-open, so back-to-back appointments are allowed.
    op.execute(
        """
        ALTER TABLE appointments
        ADD CONSTRAINT ex_appointments_no_overlap
        EXCLUDE USING gist (
            resource_id WITH =,
            tstzrange(start_time, end_time, '[)') WITH &&
        ) WHERE (status = 'confirmed')
        """
    )


def downgrade() -> None:
    """Remove every table created by upgrade()."""
    for table in ("appointments", "resources", "services", "customers", "users"):
        op.drop_table(table)
