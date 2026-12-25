"""Hồ sơ người học: mục tiêu, trình độ tự đánh giá, thời gian học mỗi tuần."""
from alembic import op
import sqlalchemy as sa

revision = '0025_learner_profiles'
down_revision = '0024_question_evidence'
branch_labels = None
depends_on = None


def upgrade():
    # Mỗi học viên tối đa 1 hồ sơ; các câu trả lời để NULL khi học viên bỏ qua bước thiết lập
    op.create_table(
        'learner_profiles',
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='CASCADE'), primary_key=True),
        sa.Column('goal', sa.Enum('foundation', 'exam', 'career', name='learner_goal'), nullable=True),
        sa.Column('level', sa.Enum('beginner', 'intermediate', 'advanced', name='learner_level'), nullable=True),
        sa.Column('weekly_hours', sa.Enum('lt2', '2to5', 'gt5', name='learner_weekly_hours'), nullable=True),
        sa.Column('skipped', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('created_at', sa.TIMESTAMP(), server_default=sa.func.now()),
        sa.Column('updated_at', sa.TIMESTAMP(), server_default=sa.func.now(), onupdate=sa.func.now()),
    )


def downgrade():
    op.drop_table('learner_profiles')
