"""Initial jobs table

Revision ID: 001_initial
Revises: 
Create Date: 2026-11-23 08:56:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '001_initial'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'jobs',
        sa.Column('id', sa.CHAR(length=36), nullable=False),
        sa.Column('source_type', sa.String(length=50), nullable=False),
        sa.Column('source_url', sa.String(length=2048), nullable=True),
        sa.Column('original_filename', sa.String(length=512), nullable=True),
        sa.Column('file_path', sa.String(length=1024), nullable=True),
        sa.Column('status', sa.String(length=50), nullable=False),
        sa.Column('reading_depth', sa.String(length=50), nullable=False),
        sa.Column('source_language', sa.String(length=10), nullable=True),
        sa.Column('output_language', sa.String(length=10), nullable=True),
        sa.Column('include_timestamps', sa.Boolean(), nullable=False, server_default='1'),
        sa.Column('preserve_examples', sa.Boolean(), nullable=False, server_default='1'),
        sa.Column('extract_definitions', sa.Boolean(), nullable=False, server_default='1'),
        sa.Column('include_takeaways', sa.Boolean(), nullable=False, server_default='1'),
        sa.Column('title', sa.String(length=1024), nullable=True),
        sa.Column('duration_seconds', sa.Float(), nullable=True),
        sa.Column('detected_language', sa.String(length=10), nullable=True),
        sa.Column('transcript_text', sa.Text(), nullable=True),
        sa.Column('transcript_segments', sa.JSON(), nullable=True),
        sa.Column('summary_text', sa.Text(), nullable=True),
        sa.Column('summary_sections', sa.JSON(), nullable=True),
        sa.Column('key_takeaways', sa.JSON(), nullable=True),
        sa.Column('topics', sa.JSON(), nullable=True),
        sa.Column('pdf_path', sa.String(length=1024), nullable=True),
        sa.Column('txt_path', sa.String(length=1024), nullable=True),
        sa.Column('srt_path', sa.String(length=1024), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('processing_started_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('processing_completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('token_usage', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )


def downgrade() -> None:
    op.drop_table('jobs')
