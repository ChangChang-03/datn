"""Hồ sơ người học: thêm mục tiêu nghề nghiệp để gợi ý khóa học theo nội dung."""
from alembic import op
import sqlalchemy as sa

revision = '0026_learner_career_goal'
down_revision = '0025_learner_profiles'
branch_labels = None
depends_on = None


def upgrade():
    # Lưu nghề có sẵn (khóa như "tester") hoặc câu học viên tự nhập; NULL khi chưa chọn
    op.add_column('learner_profiles', sa.Column('career_goal', sa.String(160), nullable=True))


def downgrade():
    op.drop_column('learner_profiles', 'career_goal')
