#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
高性能敏感词过滤引擎 - 基于AC自动机（Aho-Corasick）实现
包含fail指针、可插拔处理器、可配置干扰字符、支持多种匹配模式
"""

import time
from typing import List, Dict, Tuple, Any, Optional, Set, Callable, Union, Iterable
from collections import deque, defaultdict
from abc import ABC, abstractmethod
from enum import Enum


class MatchMode(Enum):
    """匹配模式枚举"""
    GREEDY = "greedy"        # 贪心最长匹配（默认）
    ALL = "all"              # 全部匹配（包括重叠）
    FIRST = "first"          # 首次匹配


class TextProcessor(ABC):
    """
    文本处理器抽象基类
    所有自定义处理器都需要继承此类
    """
    
    @abstractmethod
    def process(self, char: str) -> str:
        """
        处理单个字符
        
        Args:
            char: 输入字符
        
        Returns:
            处理后的字符，如果返回None表示该字符应该被跳过
        """
        pass
    
    @abstractmethod
    def get_name(self) -> str:
        """返回处理器名称"""
        pass


class LowercaseProcessor(TextProcessor):
    """大小写归一化处理器"""
    
    def process(self, char: str) -> str:
        return char.lower()
    
    def get_name(self) -> str:
        return "lowercase"


class FullWidthProcessor(TextProcessor):
    """全角转半角处理器"""
    
    def process(self, char: str) -> str:
        code = ord(char)
        # 全角字符范围：65281-65374 对应半角 33-126
        if 65281 <= code <= 65374:
            return chr(code - 65248)
        # 全角空格
        elif code == 12288:
            return ' '
        return char
    
    def get_name(self) -> str:
        return "fullwidth_to_halfwidth"


class TraditionalSimplifiedProcessor(TextProcessor):
    """
    简繁体映射处理器
    支持：简体->繁体，繁体->简体，双向映射
    """
    
    # 常用简繁体映射表（示例）
    # 格式: {繁体: 简体}
    TRAD_TO_SIMP = {
        '繁': '繁', '體': '体', '與': '与', '爲': '为', '麼': '么',
        '這': '这', '對': '对', '會': '会', '來': '来', '說': '说',
        '該': '该', '資': '资', '訊': '讯', '電': '电', '腦': '脑',
        '學': '学', '習': '习', '軟': '软', '盤': '盘', '記': '记',
        '憶': '忆', '積': '积', '極': '极', '過': '过', '統': '统',
        '繫': '系', '連': '连', '傳': '传', '輸': '输', '讀': '读',
        '寫': '写', '刪': '删', '詢': '询', '濾': '滤', '換': '换',
        '編': '编', '輯': '辑', '復': '复', '貼': '贴', '銷': '销',
        '開': '开', '關': '关', '閉': '闭', '啟': '启', '動': '动',
        '暫': '暂', '繼': '继', '續': '续', '載': '载', '導': '导',
        '匯': '汇', '總': '总', '結': '结', '計': '计', '報': '报',
        '圖': '图', '線': '线', '條': '条', '餅': '饼', '點': '点',
        '達': '达', '熱': '热', '區': '区', '範': '范', '圍': '围',
        '邊': '边', '標': '标', '軸': '轴', '網': '网', '絡': '络',
        '節': '节', '鏈': '链', '徑': '径', '頻': '频', '帶': '带',
        '寬': '宽', '遲': '迟', '丟': '丢', '錯': '错', '誤': '误',
        '吞': '吞', '吐': '吐', '並': '并', '發': '发', '緩': '缓',
        '衝': '冲', '隊': '队', '棧': '栈', '疊': '叠', '樹': '树',
        '構': '构', '術': '术', '複': '复', '雜': '杂', '時': '时',
        '間': '间', '穩': '稳', '擴': '扩', '維': '维', '護': '护',
        '隱': '隐', '機': '机', '認': '认', '證': '证', '權': '权',
        '簽': '签', '驗': '验', '審': '审', '誌': '志', '監': '监',
        '控': '控', '警': '警', '郵': '邮', '訊': '讯', '廣': '广',
        '組': '组', '織': '织', '機': '机', '構': '构', '團': '团',
        '隊': '队', '門': '门', '崗': '岗', '職': '职', '務': '务',
        '戶': '户', '員': '员', '數': '数', '據': '据', '庫': '库',
        '運': '运', '維': '维', '師': '师', '測': '测', '試': '试',
        '產': '产', '經': '经', '項': '项', '監': '监', '執': '执',
        '財': '财', '副': '副', '董': '董', '長': '长', '股': '股',
        '東': '东', '夥': '伙', '應': '应', '銷': '销', '製': '制',
        '顧': '顾', '終': '终',
    }
    
    def __init__(self, mode: str = 'both'):
        """
        初始化简繁体处理器
        
        Args:
            mode: 'trad_to_simp' (繁体->简体), 'simp_to_trad' (简体->繁体), 'both' (双向归一)
        """
        self.mode = mode
        # 构建反向映射
        self.simp_to_trad = {v: k for k, v in self.TRAD_TO_SIMP.items()}
    
    def process(self, char: str) -> str:
        if self.mode == 'trad_to_simp':
            return self.TRAD_TO_SIMP.get(char, char)
        elif self.mode == 'simp_to_trad':
            return self.simp_to_trad.get(char, char)
        else:  # both - 统一转换为简体
            return self.TRAD_TO_SIMP.get(char, char)
    
    def get_name(self) -> str:
        return f"traditional_simplified({self.mode})"


class HomophoneProcessor(TextProcessor):
    """
    同音字映射处理器
    使用用户提供的同音字词典进行映射
    """
    
    # 默认同音字映射表（示例）
    DEFAULT_HOMOPHONES = {
        # 数字谐音
        '0': ['零', '灵', '领', '令', '另'],
        '1': ['一', '壹', '伊', '依', '医'],
        '2': ['二', '贰', '而', '儿', '尔'],
        '3': ['三', '叁', '山', '珊', '衫'],
        '4': ['四', '肆', '死', '寺', '似'],
        '5': ['五', '伍', '吾', '午', '武'],
        '6': ['六', '陆', '路', '录', '鹿'],
        '7': ['七', '柒', '期', '其', '奇'],
        '8': ['八', '捌', '巴', '扒', '吧'],
        '9': ['九', '玖', '久', '酒', '九'],
        
        # 常见敏感词同音字
        '色': ['涩', '瑟', '塞', '穑'],
        '情': ['晴', '氰', '擎', '蜻'],
        '毒': ['独', '读', '犊', '渎'],
        '赌': ['堵', '睹', '杜', '肚'],
        '枪': ['腔', '羌', '锵', '羟'],
        '支': ['知', '之', '芝', '枝'],
        '暴': ['爆', '曝', '瀑', '刨'],
        '力': ['立', '利', '历', '丽'],
        '组': ['祖', '阻', '诅', '俎'],
        '织': ['职', '值', '直', '植'],
    }
    
    def __init__(self, homophone_dict: Dict[str, List[str]] = None, normalize_to: str = 'first'):
        """
        初始化同音字处理器
        
        Args:
            homophone_dict: 同音字映射字典，格式：{基准字: [同音字列表]}
            normalize_to: 归一化方式，'first' 表示所有同音字归一到列表第一个字
        """
        self.homophone_dict = homophone_dict or self.DEFAULT_HOMOPHONES
        self.normalize_to = normalize_to
        
        # 构建反向映射：每个同音字 -> 基准字
        self.char_to_base = {}
        for base_char, homophones in self.homophone_dict.items():
            # 基准字也映射到自己
            self.char_to_base[base_char] = base_char
            for homo_char in homophones:
                self.char_to_base[homo_char] = base_char
    
    def _rebuild_char_map(self):
        """重新构建字符映射表"""
        self.char_to_base = {}
        for base_char, homophones in self.homophone_dict.items():
            # 基准字也映射到自己
            self.char_to_base[base_char] = base_char
            for homo_char in homophones:
                self.char_to_base[homo_char] = base_char
    
    def process(self, char: str) -> str:
        return self.char_to_base.get(char, char)
    
    def get_name(self) -> str:
        return f"homophone({len(self.char_to_base)} chars)"
    
    def load_dict_from_file(self, filepath: str, encoding: str = 'utf-8') -> int:
        """
        从文件加载同音字表
        
        文件格式支持：
        1. 每行一个同音字组：基准字 同音字1 同音字2 ...（空格分隔）
           示例：
           色 涩 瑟 塞
           情 晴 氰 擎
           毒 独 读 犊
        
        2. 也支持JSON格式
        
        Args:
            filepath: 同音字表文件路径
            encoding: 文件编码
        
        Returns:
            加载的同音字组数量
        """
        import json
        
        loaded_count = 0
        new_dict = {}
        
        try:
            # 先尝试JSON格式
            with open(filepath, 'r', encoding=encoding) as f:
                content = f.read()
                try:
                    # 尝试解析JSON
                    data = json.loads(content)
                    if isinstance(data, dict):
                        for base_char, homophones in data.items():
                            if isinstance(homophones, list) and base_char:
                                new_dict[base_char] = homophones
                                loaded_count += 1
                except json.JSONDecodeError:
                    # 不是JSON，尝试空格分隔的文本格式
                    pass
            
            # 如果不是JSON或JSON解析失败，尝试文本格式
            if loaded_count == 0:
                with open(filepath, 'r', encoding=encoding) as f:
                    for line in f:
                        line = line.strip()
                        if not line or line.startswith('#'):
                            continue
                        
                        # 按空格分割
                        parts = line.split()
                        if len(parts) >= 1:
                            base_char = parts[0]
                            homophones = parts[1:] if len(parts) > 1 else []
                            new_dict[base_char] = homophones
                            loaded_count += 1
        
        except Exception as e:
            raise RuntimeError(f"加载同音字表失败: {e}")
        
        # 更新字典并重建映射
        if loaded_count > 0:
            self.homophone_dict = new_dict
            self._rebuild_char_map()
        
        return loaded_count
    
    def load_dict_from_list(self, homophone_list: List[Tuple[str, List[str]]]) -> int:
        """
        从列表加载同音字表
        
        Args:
            homophone_list: 同音字组列表，格式：[(基准字, [同音字列表]), ...]
        
        Returns:
            加载的同音字组数量
        """
        loaded_count = 0
        new_dict = {}
        
        for base_char, homophones in homophone_list:
            if base_char and isinstance(homophones, list):
                new_dict[base_char] = homophones
                loaded_count += 1
        
        # 更新字典并重建映射
        if loaded_count > 0:
            self.homophone_dict = new_dict
            self._rebuild_char_map()
        
        return loaded_count
    
    def add_homophone_group(self, base_char: str, homophones: List[str]) -> bool:
        """
        添加单个同音字组
        
        Args:
            base_char: 基准字
            homophones: 同音字列表
        
        Returns:
            是否成功添加
        """
        if not base_char:
            return False
        
        self.homophone_dict[base_char] = homophones
        # 重建映射
        self._rebuild_char_map()
        return True
    
    def clear_dict(self):
        """清空同音字表"""
        self.homophone_dict = {}
        self.char_to_base = {}


class ACNode:
    """
    AC自动机节点类
    """
    __slots__ = ('children', 'fail', 'output', 'depth')
    
    def __init__(self, depth: int = 0):
        self.children = {}              # 子节点映射: {char -> ACNode}
        self.fail = None                # fail指针
        self.output = []                # 输出列表：存储在此节点结束的所有模式
        self.depth = depth              # 节点深度（用于匹配长度计算）


class ACAutomaton:
    """
    Aho-Corasick自动机实现
    
    核心特性：
    1. 真正的AC自动机，包含fail指针
    2. 一次遍历，不回退
    3. 可插拔处理器链
    4. 可配置干扰字符
    5. 支持多种匹配模式
    """
    
    # 默认干扰字符集合 - 只包含最常见的特殊符号
    # 不包含数字、中文标点（句号、逗号等）
    # 用户可按需添加更多干扰字符
    _DEFAULT_NOISE_CHARS = set([
        '!', '@', '#', '$', '%', '^', '&', '*',
        '(', ')', '-', '_', '=', '+', '[', ']',
        '{', '}', '|', '\\', ';', ':', '"', "'",
        '<', '>', '/', '?', '`', '~',
    ])
    
    # 更多可选的干扰字符（用户可按需添加）：
    # 中文特殊符号：
    # '·', '｜', '「', '」', '『', '』', '【', '】', '〔', '〕', '〖', '〗'
    #
    # 罗马数字：
    # 'Ⅰ', 'Ⅱ', 'Ⅲ', 'Ⅳ', 'Ⅴ', 'Ⅵ', 'Ⅶ', 'Ⅷ', 'Ⅸ', 'Ⅹ'
    #
    # 带圈数字/字母：
    # '①', '②', '③', '④', '⑤', '⑥', '⑦', '⑧', '⑨', '⑩',
    # '⑪', '⑫', '⑬', '⑭', '⑮', '⑯', '⑰', '⑱', '⑲', '⑳',
    # 'Ⓐ', 'Ⓑ', 'Ⓒ', 'Ⓓ', 'Ⓔ', 'Ⓕ', 'Ⓖ', 'Ⓗ', 'Ⓘ', 'Ⓙ',
    # 'ⓐ', 'ⓑ', 'ⓒ', 'ⓓ', 'ⓔ', 'ⓕ', 'ⓖ', 'ⓗ', 'ⓘ', 'ⓙ',
    # 'ⓚ', 'ⓛ', 'ⓜ', 'ⓝ', 'ⓞ', 'ⓟ', 'ⓠ', 'ⓡ', 'ⓢ', 'ⓣ',
    # 'ⓤ', 'ⓥ', 'ⓦ', 'ⓧ', 'ⓨ', 'ⓩ'
    #
    # 箭头符号：
    # '→', '←', '↑', '↓', '↔', '↕', '↖', '↗', '↘', '↙'
    #
    # 几何图形：
    # '▲', '▼', '◀', '▶', '■', '□', '●', '○', '◆', '◇',
    # '★', '☆', '◎', '△', '▽', '▷', '◁', '◉', '◑', '◐'
    #
    # 特殊符号：
    # '♂', '♀', '♠', '♣', '♥', '♦', '♤', '♧', '♡', '♢',
    # '☀', '☁', '☂', '☃', '☄', '☎', '☏', '☐', '☑', '☒',
    # '☢', '☣', '☠', '☯', '☮', '☭', '☪', '☫', '☬', '☸',
    # '☹', '☺', '☻', '☼', '☽', '☾', '☿', '♈', '♉', '♊',
    # '♋', '♌', '♍', '♎', '♏', '♐', '♑', '♒', '♓', '♔',
    # '♕', '♖', '♗', '♘', '♙', '♚', '♛', '♜', '♝', '♞',
    # '♟', '♨', '♩', '♪', '♫', '♬', '♭', '♮', '♯', '♰',
    # '♱', '♲', '♳', '♴', '♵', '♶', '♷', '♸', '♹', '♺',
    # '♻', '♼', '♽', '♾', '♿', '〘', '〙', '〚', '〛', '〝',
    # '〞', '〟', '〰'
    #
    # 使用示例：
    # filter.add_noise_chars(['①', '②', '③', '→', '←', '★', '☆'])
    
    def __init__(
        self,
        noise_chars: Optional[Set[str]] = None,
        processors: Optional[List[TextProcessor]] = None,
        match_mode: MatchMode = MatchMode.GREEDY
    ):
        """
        初始化AC自动机
        
        Args:
            noise_chars: 干扰字符集合，如果为None则使用默认集合
            processors: 文本处理器链，按顺序执行
            match_mode: 匹配模式
        """
        self._root = ACNode()
        self._patterns = []               # 存储所有模式
        self._built = False               # 是否已构建fail指针
        self._word_count = 0              # 词库大小
        
        # 干扰字符配置
        self._noise_chars = noise_chars.copy() if noise_chars else self._DEFAULT_NOISE_CHARS.copy()
        
        # 文本处理器链
        self._processors = processors or []
        
        # 匹配模式
        self._match_mode = match_mode
        
        # 内置默认处理器
        self._default_processors = [
            FullWidthProcessor(),    # 全角转半角
            LowercaseProcessor(),    # 大小写归一
        ]
    
    def add_noise_char(self, char: str):
        """添加单个干扰字符"""
        self._noise_chars.add(char)
    
    def add_noise_chars(self, chars: Iterable[str]):
        """批量添加干扰字符"""
        self._noise_chars.update(chars)
    
    def remove_noise_char(self, char: str):
        """移除单个干扰字符"""
        self._noise_chars.discard(char)
    
    def clear_noise_chars(self):
        """清空所有干扰字符"""
        self._noise_chars.clear()
    
    def set_match_mode(self, mode: MatchMode):
        """设置匹配模式"""
        self._match_mode = mode
    
    def add_processor(self, processor: TextProcessor):
        """添加文本处理器"""
        self._processors.append(processor)
    
    def clear_processors(self):
        """清空所有自定义处理器"""
        self._processors.clear()
    
    def _process_char(self, char: str) -> Optional[str]:
        """
        对字符应用所有处理器
        
        Args:
            char: 原始字符
        
        Returns:
            处理后的字符，如果应该跳过则返回None
        """
        # 先应用默认处理器
        for processor in self._default_processors:
            char = processor.process(char)
            if char is None:
                return None
        
        # 再应用自定义处理器
        for processor in self._processors:
            char = processor.process(char)
            if char is None:
                return None
        
        return char
    
    def add_word(self, word: str) -> bool:
        """
        添加单个敏感词到Trie树
        
        Args:
            word: 要添加的敏感词
        
        Returns:
            是否成功添加（重复返回False）
        """
        if not word or len(word.strip()) == 0:
            return False
        
        word = word.strip()
        original_word = word
        
        # 对词进行预处理（应用处理器）
        processed_chars = []
        for char in word:
            processed = self._process_char(char)
            if processed is not None:
                processed_chars.append(processed)
        
        if not processed_chars:
            return False  # 处理后为空
        
        # 检查是否已存在
        current = self._root
        for char in processed_chars:
            if char in current.children:
                current = current.children[char]
            else:
                break
        else:
            # 遍历完成，检查是否已标记
            if original_word in current.output:
                return False
        
        # 重新构建路径
        current = self._root
        for i, char in enumerate(processed_chars):
            if char not in current.children:
                current.children[char] = ACNode(depth=i + 1)
            current = current.children[char]
        
        # 添加到输出列表
        if original_word not in current.output:
            current.output.append(original_word)
            self._patterns.append(original_word)
            self._word_count += 1
            self._built = False  # 需要重新构建fail指针
            return True
        
        return False
    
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
    
    def build(self):
        """
        构建fail指针（BFS）
        这是AC自动机的核心步骤
        """
        if self._built:
            return
        
        queue = deque()
        
        # 1. 根节点的fail指向None
        self._root.fail = None
        
        # 2. 第一层节点的fail指向根节点
        for child in self._root.children.values():
            child.fail = self._root
            queue.append(child)
        
        # 3. BFS构建fail指针
        while queue:
            current_node = queue.popleft()
            
            # 遍历当前节点的所有子节点
            for char, child_node in current_node.children.items():
                queue.append(child_node)
                
                # 寻找fail指针
                fail_node = current_node.fail
                
                while fail_node is not None:
                    if char in fail_node.children:
                        child_node.fail = fail_node.children[char]
                        # 合并输出（fail链上的输出）
                        child_node.output.extend(child_node.fail.output)
                        break
                    fail_node = fail_node.fail
                
                # 如果没找到，fail指向根
                if fail_node is None:
                    child_node.fail = self._root
        
        self._built = True
    
    def is_noise_char(self, char: str) -> bool:
        """
        判断是否为干扰字符
        """
        return char in self._noise_chars
    
    def scan(
        self,
        text: str,
        replace_char: str = '*',
        match_mode: Optional[MatchMode] = None
    ) -> Tuple[str, Dict[str, int], int, List[Dict[str, Any]]]:
        """
        全文本扫描 - 真正的AC自动机算法，一次遍历不回退
        
        Args:
            text: 待扫描文本
            replace_char: 替换字符
            match_mode: 匹配模式（覆盖默认值）
        
        Returns:
            Tuple[脱敏文本, 命中统计字典, 总命中次数, 详细匹配列表]
        """
        # 自动构建fail指针（用户无需手动调用）
        if not self._built:
            self.build()
        
        mode = match_mode or self._match_mode
        text_len = len(text)
        result = list(text)
        hit_stats = defaultdict(int)
        total_hits = 0
        matches = []  # 详细匹配信息
        
        # 预计算有效字符位置映射
        # valid_indices: 有效字符在原始文本中的位置列表
        # raw_to_valid: 原始位置 -> 有效字符索引的映射（如果是干扰字符则为-1）
        valid_indices = []
        raw_to_valid = [-1] * text_len
        processed_chars = []  # 预计算处理后的字符
        
        valid_idx = 0
        for i in range(text_len):
            char = text[i]
            if self.is_noise_char(char):
                raw_to_valid[i] = -1
                continue
            
            processed = self._process_char(char)
            if processed is None:
                raw_to_valid[i] = -1
                continue
            
            raw_to_valid[i] = valid_idx
            valid_indices.append(i)
            processed_chars.append(processed)
            valid_idx += 1
        
        current = self._root
        
        # 用于记录需要替换的区间
        replace_intervals = []  # List[Tuple(start, end, word)]
        
        # 遍历有效字符
        for valid_idx, processed in enumerate(processed_chars):
            # 原始文本位置
            raw_pos = valid_indices[valid_idx]
            
            # AC自动机状态转移
            # 如果当前字符不在子节点中，跟随fail指针
            while current is not None and processed not in current.children:
                current = current.fail
            
            if current is None:
                current = self._root
                continue
            
            # 找到匹配的子节点
            current = current.children[processed]
            
            # 检查输出（所有匹配）
            if current.output:
                # 当前节点深度（有效字符数）
                match_depth = current.depth
                
                # 直接通过valid_indices数组获取起始位置
                # valid_idx - match_depth + 1 是起始有效字符的索引
                start_valid_idx = valid_idx - match_depth + 1
                if start_valid_idx >= 0:
                    start_pos = valid_indices[start_valid_idx]
                    
                    # 记录所有匹配
                    for word in current.output:
                        matches.append({
                            'word': word,
                            'start': start_pos,
                            'end': raw_pos,
                            'length': len(word),
                            'depth': match_depth
                        })
                        
                        # 记录替换区间
                        replace_intervals.append((start_pos, raw_pos, word))
                        
                        # 统计
                        hit_stats[word] += 1
                        total_hits += 1
        
        # 根据匹配模式处理替换
        if mode == MatchMode.GREEDY:
            # 贪心最长匹配：对于重叠区间，只保留最长的
            replace_intervals = self._greedy_merge(replace_intervals)
        elif mode == MatchMode.FIRST:
            # 首次匹配：只保留每个位置第一次匹配
            replace_intervals = self._first_match_merge(replace_intervals)
        # ALL模式：保留所有
        
        # 执行替换
        for start, end, word in replace_intervals:
            word_len = len(word)
            # 只替换有效字符
            replace_count = 0
            for pos in range(start, end + 1):
                if not self.is_noise_char(text[pos]):
                    result[pos] = replace_char
                    replace_count += 1
                    if replace_count >= word_len:
                        break
        
        return ''.join(result), dict(hit_stats), total_hits, matches
    
    def _greedy_merge(self, intervals: List[Tuple[int, int, str]]) -> List[Tuple[int, int, str]]:
        """
        贪心合并：只保留最长的匹配
        """
        if not intervals:
            return []
        
        # 按起始位置排序
        sorted_intervals = sorted(intervals, key=lambda x: (x[0], -len(x[2])))
        
        result = []
        last_end = -1
        
        for start, end, word in sorted_intervals:
            # 如果不重叠，添加
            if start > last_end:
                result.append((start, end, word))
                last_end = end
            else:
                # 重叠，比较长度
                last_len = len(result[-1][2])
                current_len = len(word)
                if current_len > last_len:
                    # 当前更长，替换
                    result[-1] = (start, end, word)
                    last_end = end
        
        return result
    
    def _first_match_merge(self, intervals: List[Tuple[int, int, str]]) -> List[Tuple[int, int, str]]:
        """
        首次匹配：只保留每个位置第一次匹配
        """
        if not intervals:
            return []
        
        # 按起始位置排序
        sorted_intervals = sorted(intervals, key=lambda x: x[0])
        
        result = []
        last_end = -1
        
        for start, end, word in sorted_intervals:
            if start > last_end:
                result.append((start, end, word))
                last_end = end
        
        return result
    
    def get_word_count(self) -> int:
        """
        获取当前词库大小
        """
        return self._word_count
    
    def clear(self):
        """
        清空词库
        """
        self._root = ACNode()
        self._patterns = []
        self._built = False
        self._word_count = 0
    
    def has_word(self, word: str) -> bool:
        """
        检查是否包含某个敏感词
        """
        if not word:
            return False
        
        if not self._built:
            self.build()
        
        processed_chars = []
        for char in word:
            processed = self._process_char(char)
            if processed is not None:
                processed_chars.append(processed)
        
        if not processed_chars:
            return False
        
        current = self._root
        for char in processed_chars:
            if char not in current.children:
                return False
            current = current.children[char]
        
        return word in current.output


# 兼容性别名 - 保持与原有代码兼容
SensitiveFilter = ACAutomaton
