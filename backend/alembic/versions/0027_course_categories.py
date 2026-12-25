"""Add a course category catalog and audience metadata."""

from alembic import op
import sqlalchemy as sa

revision = "0027_course_categories"
down_revision = "0026_learner_career_goal"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "course_categories",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("slug", sa.String(120), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.UniqueConstraint("name", name="uq_course_categories_name"),
        sa.UniqueConstraint("slug", name="uq_course_categories_slug"),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
    )
    op.add_column("courses", sa.Column("category_id", sa.Integer(), nullable=True))
    op.add_column("courses", sa.Column("audience", sa.String(200), nullable=True))
    op.create_foreign_key(
        "fk_courses_category", "courses", "course_categories",
        ["category_id"], ["id"], ondelete="RESTRICT",
    )


def downgrade():
    op.drop_constraint("fk_courses_category", "courses", type_="foreignkey")
    op.drop_column("courses", "audience")
    op.drop_column("courses", "category_id")
    op.drop_table("course_categories")
