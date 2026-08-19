# -*- coding: utf-8 -*-
"""core.growth.collectors.base —— 采集器基类。"""
from core.growth.queue import GrowthQueue


class BaseCollector:
    """所有采集器的基类。采集器只写队列，绝不修改回复文本。

    子类可定义任意采集入口方法（collect / collect_correction /
    register_advice 等），本基类只负责注入 queue 依赖。
    """

    def __init__(self, queue: GrowthQueue):
        self.queue = queue
