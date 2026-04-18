#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
高性能敏感词过滤引擎 - 基于DFA算法实现
支持动态加载词库、干扰字符过滤、全文本高效扫描
"""

import time
import re
from typing import List, Dict, Tuple, Any
from collections import defaultdict


class DFANode:
    """DFA节点类
    每个节点代表一个字符状态
    """
    __slots__ = ('children', 'is_end', 'word')  # 使用__slots__优化内存访问速度
    
    def __init__(self):
        self.children = {}  # 子节点映射: {字符 -> DFANode
        self.is_end = False  # 是否为敏感词结尾
        self.word = None  # 完整的敏感词


class SensitiveFilter:
    """
    高性能敏感词过滤引擎
    
    核心特性:
    1. 基于DFA算法 - O(n)时间复杂度
    2. 支持动态词库加载
    3. 支持干扰字符过滤
    4. 全文本高效扫描
    5. 脱敏替换与命中统计
    """
    
    # 干扰字符集合 - 这些字符会被自动过滤掉
    _NOISE_CHARS = set([
        ' ', '\t', '\n', '\r', '\f', '\v',
        '!', '@', '#', '$', '%', '^', '&', '*',
        '(', ')', '-', '_', '=', '+', '[', ']',
        '{', '}', '|', '\\', ';', ':', '"', "'",
        ',', '.', '<', '>', '/', '?', '`', '~',
        '·', '。', '，', '；', '：', '？', '！',
        '、', '｜', '「', '」', '『', '』', '【',
        '】', '（', '）', '［', '］', '｛', '｝',
        '〈', '〉', '《', '》', '〔', '〕', '—',
        '…', '—', '～', '‘', '’', '“', '”',
        '〃', '々', '〆', '〇', '〈', '〉', '《',
        '》', '「', '」', '『', '』', '【', '】',
        '〒', '〓', '〔', '〕', '〖', '〗', '〘',
        '〙', '〚', '〛', '〝', '〞', '〟', '〰',
        '1', '2', '3', '4', '5', '6', '7', '8', '9', '0',
        'Ⅰ', 'Ⅱ', 'Ⅲ', 'Ⅳ', 'Ⅴ', 'Ⅵ', 'Ⅶ', 'Ⅷ', 'Ⅸ', 'Ⅹ',
        '①', '②', '③', '④', '⑤', '⑥', '⑦', '⑧', '⑨', '⑩',
        '⑪', '⑫', '⑬', '⑭', '⑮', '⑯', '⑰', '⑱', '⑲', '⑳',
        '⑴', '⑵', '⑶', '⑷', '⑸', '⑹', '⑺', '⑻', '⑼', '⑽',
        'Ⓐ', 'Ⓑ', 'Ⓒ', 'Ⓓ', 'Ⓔ', 'Ⓕ', 'Ⓖ', 'Ⓗ', 'Ⓘ', 'Ⓙ',
        'ⓐ', 'ⓑ', 'ⓒ', 'ⓓ', 'ⓔ', 'ⓕ', 'ⓖ', 'ⓗ', 'ⓘ', 'ⓙ',
        'ⓚ', 'ⓛ', 'ⓜ', 'ⓝ', 'ⓞ', 'ⓟ', 'ⓠ', 'ⓡ', 'ⓢ', 'ⓣ',
        'ⓤ', 'ⓥ', 'ⓦ', 'ⓧ', 'ⓨ', 'ⓩ',
    ])
    
    def __init__(self, noise_chars=None):
        self._root = DFANode()
        self._word_count = 0
        self._noise_chars = self._NOISE_CHARS.copy()
        if noise_chars:
            self._noise_chars.update(noise_chars)
    
    def _normalize_char(self, char: str) -> str:
        """
        字符归一化处理
        - 小写转换
        - 全角转半角
        """
        if not char:
            return None
        
        # 全角转半角 (全角范围：65281-65374 -> 半角：33-126)
        code = ord(char)
        if 65281 <= code <= 65374:
            char = chr(code - 65248)
        # 全角空格
        elif code == 12288:
            char = ' '
        
        # 小写转换
        return char.lower()
    
    def add_word(self, word: str) -> bool:
        """
        添加单个敏感词
        """
        if not word or len(word.strip()) == 0:
            return False
        
        word = word.strip()
        current = self._root
        word_lower = word.lower()
        
        for char in word_lower:
            normalized = self._normalize_char(char)
            if normalized is None:
                continue
            
            if normalized not in current.children:
                current.children[normalized] = DFANode()
            current = current.children[normalized]
        
        if current.is_end:
            return False  # 已存在
        
        current.is_end = True
        current.word = word
        self._word_count += 1
        return True
    
    def add_words(self, words: List[str]) -> int:
        """
        批量添加敏感词
        """
        count = 0
        for word in words:
            if self.add_word(word):
                count += 1
        return count
    
    def load_from_file(self, filepath: str, encoding: str = 'utf-8') -> int:
        """
        从文件加载敏感词库
        支持动态加载
        """
        count = 0
        with open(filepath, 'r', encoding=encoding) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#'):
                    if self.add_word(line):
                        count += 1
        return count
    
    def load_from_list(self, words: List[str]) -> int:
        """
        从列表加载敏感词
        """
        return self.add_words(words)
    
    def is_noise_char(self, char: str) -> bool:
        """
        判断是否为干扰字符
        """
        return char in self._noise_chars
    
    def filter_text(self, text: str) -> str:
        """
        过滤干扰字符，返回过滤后的字符迭代器
        """
        for char in text:
            if not self.is_noise_char(char):
                yield char
    
    def scan(self, text: str, replace_char: str = '*') -> Tuple[str, Dict[str, int], int]:
        """
        全文本高效扫描 - 核心算法
        
        Args:
            text: 待扫描文本
            replace_char: 替换字符
        
        Returns:
            Tuple[脱敏文本, 命中统计字典, 总命中次数]
        
        算法说明：
        1. 使用双指针技术处理干扰字符
        2. DFA状态机跟踪匹配状态
        3. 贪婪匹配（最长匹配优先）
        """
        text_len = len(text)
        result = list(text)  # 转换为列表以便修改
        hit_stats = defaultdict(int)
        total_hits = 0
        
        i = 0  # 当前位置
        
        while i < text_len:
            current = self._root
            match_end = -1
            match_word = None
            temp_j = i
            
            # 从i位置开始匹配
            j = i
            while j < text_len:
                char = text[j]
                
                # 跳过干扰字符（但要记录位置用于替换）
                if self.is_noise_char(char):
                    j += 1
                    continue
                
                # 字符归一化
                normalized = self._normalize_char(char)
                if normalized is None:
                    j += 1
                    continue
                
                # DFA状态转移
                if normalized not in current.children:
                    break
                
                current = current.children[normalized]
                
                # 如果找到一个匹配，记录下来（贪婪匹配）
                if current.is_end:
                    match_end = j
                    match_word = current.word
                    temp_j = j + 1
                
                j += 1
            
            # 如果找到匹配
            if match_end >= 0 and match_word:
                # 统计命中
                hit_stats[match_word] += 1
                total_hits += 1
                
                # 替换从i到match_end的所有字符（包括干扰字符）
                word_len = len(match_word)
                replace_str = replace_char * word_len
                
                # 找到实际需要替换的位置范围
                k = i
                replace_count = 0
                while k <= match_end:
                    if not self.is_noise_char(text[k]):
                        result[k] = replace_char
                        replace_count += 1
                    k += 1
                
                # 跳转到匹配结束的下一个位置
                i = match_end + 1
            else:
                i += 1
        
        return ''.join(result), dict(hit_stats), total_hits
    
    def fast_scan(self, text: str, replace_char: str = '*') -> Tuple[str, Dict[str, int], int]:
        """
        更高效的扫描算法 - 优化版本
        
        优化点：
        1. 预计算干扰字符检测
        2. 使用内存优化
        """
        text_len = len(text)
        result = list(text)
        hit_stats = defaultdict(int)
        total_hits = 0
        
        i = 0
        noise_chars = self._noise_chars
        normalize_char = self._normalize_char
        
        while i < text_len:
            current = self._root
            match_end = -1
            match_word = None
            
            j = i
            match_char_count = 0  # 匹配到的有效字符数
            
            while j < text_len:
                char = text[j]
                
                # 快速干扰字符检测
                if char in noise_chars:
                    j += 1
                    continue
                
                normalized = normalize_char(char)
                if normalized is None:
                    j += 1
                    continue
                
                if normalized not in current.children:
                    break
                
                current = current.children[normalized]
                match_char_count += 1
                
                if current.is_end:
                    match_end = j
                    match_word = current.word
                
                j += 1
            
            if match_end >= 0 and match_word:
                hit_stats[match_word] += 1
                total_hits += 1
                
                # 替换所有有效字符
                k = i
                while k <= match_end:
                    if text[k] not in noise_chars:
                        result[k] = replace_char
                    k += 1
                
                i = match_end + 1
            else:
                i += 1
        
        return ''.join(result), dict(hit_stats), total_hits
    
    def get_word_count(self) -> int:
        """
        获取当前词库大小
        """
        return self._word_count
    
    def clear(self):
        """
        清空词库
        """
        self._root = DFANode()
        self._word_count = 0
    
    def has_word(self, word: str) -> bool:
        """
        检查是否包含某个敏感词
        """
        if not word:
            return False
        
        current = self._root
        for char in word.lower():
            normalized = self._normalize_char(char)
            if normalized is None:
                continue
            if normalized not in current.children:
                return False
            current = current.children[normalized]
        
        return current.is_end
