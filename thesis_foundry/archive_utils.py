#!/usr/bin/env python3
import os
import re
from datetime import datetime
from typing import Optional

ARCHIVE_OUTPUTS = os.environ.get('ARCHIVE_OUTPUTS', 'false').lower() == 'true'
ARCHIVE_VERSION = 'v1'


def make_topic_slug(main_thesis: str = '', source_topic: str = '', max_len: int = 60) -> str:
    source = (main_thesis or source_topic or 'untitled_topic').strip().lower()
    source = source.replace('-', '_')
    source = re.sub(r'\s+', '_', source)
    source = re.sub(r'[^a-z0-9_]', '', source)
    source = re.sub(r'_+', '_', source).strip('_')
    if not source:
        source = 'untitled_topic'
    return source[:max_len].rstrip('_') or 'untitled_topic'


def make_archive_timestamp(dt: Optional[datetime] = None) -> str:
    dt = dt or datetime.now()
    return dt.strftime('%Y-%m-%d_%H%M%S')
