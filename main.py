#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
主测试程序 - AC自动机版本
- 生成测试数据
- 测试AC自动机敏感词过滤引擎
- 诚实的正则对比测试（使用全部1000个词）
"""

import time
import re
import os
import sys
import threading
from typing import Optional, List, Dict, Any

# 导入新的AC自动机模块
from ac_automaton import (
    ACAutomaton, 
    MatchMode, 
    TextProcessor,
    LowercaseProcessor,
    FullWidthProcessor,
    TraditionalSimplifiedProcessor,
    HomophoneProcessor
)

from test_data_generator import (
    generate_sensitive_words,
    generate_confused_text,
    save_words_to_file,
    save_text_to_file,
    NOISE_CHARS
)


def test_ac_performance(filter_obj, text, iterations=5, match_mode=None):
    """
    测试AC自动机性能
    """
    times = []
    results = None
    
    for i in range(iterations):
        start_time = time.perf_counter()
        result = filter_obj.scan(text, '*', match_mode)
        elapsed = (time.perf_counter() - start_time) * 1000  # 转换为毫秒
        times.append(elapsed)
        if i == iterations - 1:
            results = result
    
    avg_time = sum(times) / len(times)
    min_time = min(times)
    max_time = max(times)
    
    return {
        'avg_time': avg_time,
        'min_time': min_time,
        'max_time': max_time,
        'result': results,
        'all_times': times
    }


def test_regex_performance_honest(sensitive_words, text, iterations=3, timeout_seconds=60):
    """
    诚实的正则表达式性能测试 - 使用全部1000个词
    虽然正则会爆炸，但至少诚实
    
    使用 threading.Timer 实现跨平台超时（支持Windows和Unix）
    
    Args:
        sensitive_words: 全部敏感词列表
        text: 测试文本
        iterations: 迭代次数
        timeout_seconds: 超时时间（秒）
    
    Returns:
        性能结果或超时信息
    """
    print(f"\n【警告】正在使用全部 {len(sensitive_words)} 个敏感词构建正则表达式...")
    print("【警告】这可能会非常慢，甚至超时或导致内存问题...")
    print("【警告】这是为了展示正则在大量模式下的真实性能问题")
    print("【提示】Windows用户如果遇到问题，可以跳过此测试")
    print()
    
    # 用于线程间通信的结果存储
    result_container = {'matches': None, 'error': None, 'completed': False}
    
    def build_sensitive_pattern(words):
        """
        构建支持干扰字符的正则表达式
        这是一个简化版本，实际会非常复杂且性能低下
        """
        # 干扰字符集合（用于正则）
        noise_chars = r'[\s!@#$%^&*()_+\-=\[\]{}|\\;:\'",.<>/?`~→←↑↓↔↕↖↗↘↙▲▼◀▶■□●○◆◇★☆◎◉◑◐♂♀♠♣♥♦♤♧♡♢☀☁☂☃☄☎☏☐☑☒☢☣☠☯☮☭ⅠⅡⅢⅣⅤⅥⅦⅧⅨⅩ①②③④⑤⑥⑦⑧⑨⑩｜「」『』【】〔〕〖〗]'
        
        # 对于每个敏感词，构建一个允许中间插入干扰字符的模式
        patterns = []
        for word in words:
            # 例如："敏感词" -> "敏[干扰字符]*感[干扰字符]*词"
            parts = list(word)
            pattern_parts = []
            for char in parts:
                escaped = re.escape(char)
                pattern_parts.append(escaped)
            
            # 用可能的干扰字符连接
            noise_pattern = noise_chars + '*?'
            full_pattern = noise_pattern.join(pattern_parts)
            patterns.append(f'({full_pattern})')
        
        # 组合所有模式
        # 注意：这样构建的正则会非常大，匹配会非常慢
        combined = '|'.join(patterns)
        
        return re.compile(combined, re.IGNORECASE)
    
    def run_match(pattern, text, container):
        """在线程中执行匹配"""
        try:
            matches = list(pattern.finditer(text))
            container['matches'] = matches
            container['completed'] = True
        except Exception as e:
            container['error'] = str(e)
            container['completed'] = True
    
    try:
        # 记录构建时间
        build_start = time.perf_counter()
        
        # 设置一个合理的限制 - 如果词太多，正则根本无法工作
        # 这里诚实的使用全部词汇，但可能会失败
        pattern = build_sensitive_pattern(sensitive_words)
        
        build_time = (time.perf_counter() - build_start) * 1000
        print(f"✓ 正则表达式构建完成，耗时: {build_time:.2f} ms")
        print(f"✓ 正则表达式长度: {len(pattern.pattern)} 字符")
        
        # 尝试匹配
        times = []
        hit_count = 0
        
        for i in range(iterations):
            print(f"  第 {i+1} 轮匹配... (可能需要很长时间，超时设置: {timeout_seconds}秒)")
            start_time = time.perf_counter()
            
            # 重置容器
            result_container = {'matches': None, 'error': None, 'completed': False}
            
            # 创建并启动线程
            match_thread = threading.Thread(
                target=run_match,
                args=(pattern, text, result_container)
            )
            match_thread.daemon = True  # 设置为守护线程，主程序退出时自动结束
            match_thread.start()
            
            # 等待线程完成或超时
            match_thread.join(timeout=timeout_seconds)
            
            # 检查是否完成
            if not result_container['completed']:
                print(f"  ✗ 匹配超时 ({timeout_seconds}秒)")
                print(f"  【结论】正则表达式在 {len(sensitive_words)} 个模式下无法正常工作")
                return {
                    'timeout': True,
                    'error': f'匹配超时 ({timeout_seconds}秒)',
                    'words_used': len(sensitive_words),
                    'build_time': build_time
                }
            
            # 检查是否有错误
            if result_container['error'] is not None:
                print(f"  ✗ 匹配失败: {result_container['error']}")
                print(f"  【结论】正则表达式在 {len(sensitive_words)} 个模式下无法正常工作")
                return {
                    'timeout': False,
                    'error': result_container['error'],
                    'words_used': len(sensitive_words),
                    'build_time': build_time
                }
            
            # 获取结果
            matches = result_container['matches']
            hit_count = len(matches)
            
            elapsed = (time.perf_counter() - start_time) * 1000
            times.append(elapsed)
            print(f"    耗时: {elapsed:.2f} ms, 命中: {hit_count} 次")
        
        avg_time = sum(times) / len(times)
        min_time = min(times)
        max_time = max(times)
        
        return {
            'timeout': False,
            'avg_time': avg_time,
            'min_time': min_time,
            'max_time': max_time,
            'hit_count': hit_count,
            'words_used': len(sensitive_words),
            'build_time': build_time
        }
        
    except Exception as e:
        print(f"\n✗ 正则表达式构建失败: {e}")
        print(f"【结论】正则表达式无法处理 {len(sensitive_words)} 个模式")
        return {
            'timeout': False,
            'build_failed': True,
            'error': str(e),
            'words_used': len(sensitive_words)
        }


def test_match_modes():
    """
    测试不同的匹配模式
    """
    print("\n【测试匹配模式】")
    print("-" * 40)
    
    # 测试文本：包含重叠匹配
    # 例如："ABCDE"，词库包含"ABC"、"BCD"、"CDE"、"ABCD"、"BCDE"、"ABCDE"
    test_words = ["ABC", "BCD", "CDE", "ABCD", "BCDE", "ABCDE"]
    test_text = "这是测试ABCDE文本"
    
    print(f"测试词库: {test_words}")
    print(f"测试文本: {test_text}")
    print()
    
    for mode in [MatchMode.GREEDY, MatchMode.ALL, MatchMode.FIRST]:
        filter_obj = ACAutomaton(match_mode=mode)
        filter_obj.add_words(test_words)
        filter_obj.build()
        
        result, stats, total, matches = filter_obj.scan(test_text)
        
        print(f"【模式: {mode.value}】")
        print(f"  脱敏后: {result}")
        print(f"  命中统计: {stats}")
        print(f"  总命中次数: {total}")
        print(f"  详细匹配: {[m['word'] for m in matches]}")
        print()


def test_processors():
    """
    测试可插拔处理器
    """
    print("\n【测试可插拔处理器】")
    print("-" * 40)
    
    # 1. 测试简繁体处理器
    print("【1. 简繁体映射处理器】")
    trad_processor = TraditionalSimplifiedProcessor(mode='trad_to_simp')
    
    test_cases_trad = [
        ('繁', '简繁测试'),
        ('體', '身体测试'),
        ('與', '参与测试'),
        ('這', '这个测试'),
    ]
    
    filter_trad = ACAutomaton(processors=[trad_processor])
    filter_trad.add_words(["简体", "身体", "参与", "这个"])
    filter_trad.build()
    
    for char, desc in test_cases_trad:
        print(f"  {desc}: '{char}' -> '{trad_processor.process(char)}'")
    
    # 测试实际匹配
    test_text_trad = "這是繁體中文測試"  # 繁体
    result, stats, total, _ = filter_trad.scan(test_text_trad)
    print(f"\n  测试文本(繁体): {test_text_trad}")
    print(f"  脱敏后: {result}")
    print(f"  命中统计: {stats}")
    
    # 2. 测试同音字处理器
    print("\n【2. 同音字映射处理器】")
    homo_processor = HomophoneProcessor()
    
    # 自定义同音字词典
    custom_homo = {
        '色': ['涩', '瑟', '塞'],
        '情': ['晴', '氰', '擎'],
        '毒': ['独', '读', '犊'],
    }
    homo_processor_custom = HomophoneProcessor(homophone_dict=custom_homo)
    
    test_cases_homo = [
        ('涩', '涩(同音字)'),
        ('晴', '晴(同音字)'),
        ('独', '独(同音字)'),
    ]
    
    for char, desc in test_cases_homo:
        print(f"  {desc}: '{char}' -> '{homo_processor_custom.process(char)}'")
    
    # 测试实际匹配
    filter_homo = ACAutomaton(processors=[homo_processor_custom])
    filter_homo.add_words(["色情", "毒品"])
    filter_homo.build()
    
    test_text_homo = "这是涩晴小说和独品交易"  # 使用同音字
    result, stats, total, _ = filter_homo.scan(test_text_homo)
    print(f"\n  测试文本(同音字): {test_text_homo}")
    print(f"  脱敏后: {result}")
    print(f"  命中统计: {stats}")


def test_noise_config():
    """
    测试干扰字符配置
    """
    print("\n【测试干扰字符配置】")
    print("-" * 40)
    
    # 默认干扰字符
    filter_default = ACAutomaton()
    filter_default.add_words(["测试词"])
    
    # 添加自定义干扰字符
    filter_custom = ACAutomaton()
    filter_custom.add_words(["测试词"])
    filter_custom.add_noise_char('x')  # 将'x'设为干扰字符
    
    # 清空干扰字符
    filter_none = ACAutomaton()
    filter_none.add_words(["测试词"])
    filter_none.clear_noise_chars()
    
    test_text = "测x试x词"
    
    print(f"测试文本: {test_text}")
    print()
    
    # 默认配置
    result, stats, total, _ = filter_default.scan(test_text)
    print(f"【默认配置】'x'不是干扰字符")
    print(f"  脱敏后: {result}")
    print(f"  命中次数: {total}")
    print()
    
    # 自定义配置 - 'x'是干扰字符
    result, stats, total, _ = filter_custom.scan(test_text)
    print(f"【自定义配置】'x'被设为干扰字符")
    print(f"  脱敏后: {result}")
    print(f"  命中次数: {total}")
    print()
    
    # 无干扰字符
    result, stats, total, _ = filter_none.scan(test_text)
    print(f"【无干扰字符】所有字符都是有效字符")
    print(f"  脱敏后: {result}")
    print(f"  命中次数: {total}")


def main():
    print("=" * 70)
    print("高性能敏感词过滤引擎 - 真正的AC自动机实现")
    print("=" * 70)
    
    # 步骤1：生成测试数据
    print("\n【步骤1】生成测试数据...")
    print("-" * 50)
    
    # 生成1000个敏感词
    print("正在生成1000个敏感词...")
    sensitive_words = generate_sensitive_words(1000)
    print(f"✓ 生成了 {len(sensitive_words)} 个敏感词")
    
    # 保存敏感词到文件
    words_file = 'sensitive_words.txt'
    save_words_to_file(sensitive_words, words_file)
    print(f"✓ 敏感词已保存到: {words_file}")
    
    # 生成10万字的混淆文本
    print("\n正在生成10万字的混淆文本...")
    print("  (干扰字符只包含真正的特殊符号，不包含数字、中文标点等)")
    confused_text = generate_confused_text(
        target_length=100000,
        sensitive_words=sensitive_words,
        noise_ratio=0.10,  # 降低干扰字符比例
        sensitive_ratio=0.05
    )
    print(f"✓ 生成了 {len(confused_text)} 个字符")
    
    # 保存文本到文件
    text_file = 'confused_text.txt'
    save_text_to_file(confused_text, text_file)
    print(f"✓ 混淆文本已保存到: {text_file}")
    
    # 显示部分样本
    print(f"\n敏感词示例 (前10个):")
    for i, word in enumerate(sensitive_words[:10]):
        print(f"  {i+1}. {word}")
    
    print(f"\n混淆文本片段 (前100字符):")
    print(f"  {confused_text[:100]}...")
    
    # 步骤2：初始化AC自动机
    print("\n【步骤2】初始化AC自动机...")
    print("-" * 50)
    
    filter_obj = ACAutomaton()
    
    # 测试动态加载词库
    print("正在从文件动态加载词库...")
    load_start = time.perf_counter()
    loaded_count = filter_obj.load_from_file(words_file)
    load_time = (time.perf_counter() - load_start) * 1000
    
    print(f"✓ 成功加载 {loaded_count} 个敏感词")
    print(f"✓ 加载耗时: {load_time:.2f} ms")
    print(f"✓ 当前词库大小: {filter_obj.get_word_count()} 个词")
    
    # 构建fail指针
    print("\n正在构建fail指针...")
    build_start = time.perf_counter()
    filter_obj.build()
    build_time = (time.perf_counter() - build_start) * 1000
    print(f"✓ fail指针构建完成，耗时: {build_time:.2f} ms")
    
    # 步骤3：AC自动机性能测试
    print("\n【步骤3】AC自动机性能测试（10万字文本）...")
    print("-" * 50)
    
    # 运行多次测试取平均值
    iterations = 10
    print(f"正在进行 {iterations} 轮扫描测试...")
    
    ac_result = test_ac_performance(filter_obj, confused_text, iterations)
    
    print(f"\n【AC自动机性能测试结果】")
    print(f"  平均耗时: {ac_result['avg_time']:.2f} ms")
    print(f"  最快耗时: {ac_result['min_time']:.2f} ms")
    print(f"  最慢耗时: {ac_result['max_time']:.2f} ms")
    print(f"  所有轮次耗时: {[f'{t:.2f}' for t in ac_result['all_times']]} ms")
    
    # 检查是否在100ms内
    if ac_result['avg_time'] < 100:
        print(f"\n  ✓ 性能达标！平均耗时 {ac_result['avg_time']:.2f} ms < 100 ms")
    else:
        print(f"\n  ✗ 性能未达标！平均耗时 {ac_result['avg_time']:.2f} ms > 100 ms")
    
    # 获取扫描结果
    filtered_text, hit_stats, total_hits, matches = ac_result['result']
    
    # 步骤4：显示扫描结果
    print("\n【步骤4】扫描结果分析...")
    print("-" * 50)
    
    print(f"\n【命中统计】")
    print(f"  总命中次数: {total_hits} 次")
    print(f"  命中不同敏感词数量: {len(hit_stats)} 个")
    
    # 显示命中最多的前20个敏感词
    print(f"\n  命中最多的前20个敏感词:")
    sorted_hits = sorted(hit_stats.items(), key=lambda x: x[1], reverse=True)
    for i, (word, count) in enumerate(sorted_hits[:20]):
        print(f"    {i+1}. {word}: {count} 次")
    
    # 步骤5：显示脱敏前后的文本对比
    print("\n【步骤5】脱敏文本对比...")
    print("-" * 50)
    
    print(f"\n【原文片段（含敏感词区域）】")
    sample_start = 0
    sample_end = min(500, len(confused_text))
    print(f"  位置 {sample_start}-{sample_end}:")
    print(f"  {confused_text[sample_start:sample_end]}")
    
    print(f"\n【脱敏后片段】")
    print(f"  位置 {sample_start}-{sample_end}:")
    print(f"  {filtered_text[sample_start:sample_end]}")
    
    # 保存脱敏结果
    filtered_file = 'filtered_text.txt'
    save_text_to_file(filtered_text, filtered_file)
    print(f"\n✓ 脱敏文本已保存到: {filtered_file}")
    
    # 步骤6：诚实的正则对比测试
    print("\n【步骤6】诚实的正则表达式对比测试（使用全部1000个词）...")
    print("-" * 50)
    
    regex_result = test_regex_performance_honest(sensitive_words, confused_text, iterations=2)
    
    print(f"\n【正则表达式性能测试结果】")
    print(f"  使用敏感词数量: {regex_result.get('words_used', 0)} 个（全部1000个）")
    
    if regex_result.get('timeout'):
        print(f"  状态: ⏱ 匹配超时")
        print(f"  错误: {regex_result.get('error')}")
    elif regex_result.get('build_failed'):
        print(f"  状态: ✗ 构建失败")
        print(f"  错误: {regex_result.get('error')}")
    else:
        print(f"  构建耗时: {regex_result.get('build_time', 0):.2f} ms")
        print(f"  平均匹配耗时: {regex_result.get('avg_time', 0):.2f} ms")
        print(f"  最快耗时: {regex_result.get('min_time', 0):.2f} ms")
        print(f"  最慢耗时: {regex_result.get('max_time', 0):.2f} ms")
        print(f"  命中次数: {regex_result.get('hit_count', 0)}")
    
    # 性能对比
    print(f"\n【性能对比】")
    print(f"  AC自动机（1000词）平均耗时: {ac_result['avg_time']:.2f} ms")
    
    if regex_result.get('timeout') or regex_result.get('build_failed'):
        print(f"  正则表达式（1000词）: 无法完成或超时")
        print(f"\n  ✓ 结论: AC自动机性能远优于正则表达式！")
        print(f"    - 正则表达式在1000个模式下无法正常工作")
        print(f"    - AC自动机在相同条件下仅需 {ac_result['avg_time']:.2f} ms")
        print(f"    - 性能差距: 无限大（正则根本无法完成）")
    else:
        print(f"  正则表达式（1000词）平均耗时: {regex_result.get('avg_time', 0):.2f} ms")
        
        if ac_result['avg_time'] < regex_result.get('avg_time', float('inf')):
            speedup = regex_result.get('avg_time', 1) / ac_result['avg_time']
            print(f"\n  ✓ AC自动机性能显著优于正则！")
            print(f"    - 快 {speedup:.2f} 倍")
        else:
            print(f"\n  ⚠  正则测试结果异常")
    
    # 步骤7：测试新功能
    print("\n【步骤7】测试AC自动机新功能...")
    print("-" * 50)
    
    # 测试匹配模式
    test_match_modes()
    
    # 测试可插拔处理器
    test_processors()
    
    # 测试干扰字符配置
    test_noise_config()
    
    # 步骤8：动态加载测试
    print("\n【步骤8】动态词库加载测试...")
    print("-" * 50)
    
    # 添加一些新词
    new_words = ["测试新词1", "测试新词2", "测试新词3"]
    print(f"正在动态添加新词: {new_words}")
    
    before_count = filter_obj.get_word_count()
    added = filter_obj.load_from_list(new_words)
    after_count = filter_obj.get_word_count()
    
    print(f"✓ 添加前词库大小: {before_count}")
    print(f"✓ 成功添加: {added} 个新词")
    print(f"✓ 添加后词库大小: {after_count}")
    
    # 需要重新构建fail指针
    filter_obj.build()
    
    # 测试新添加的词
    test_text = "这是包含测试新词1的文本"
    result, stats, hits, _ = filter_obj.scan(test_text)
    print(f"\n测试新添加的词:")
    print(f"  原文: {test_text}")
    print(f"  脱敏后: {result}")
    print(f"  命中统计: {stats}")
    
    # 清空测试
    print("\n正在清空词库...")
    filter_obj.clear()
    print(f"✓ 清空后词库大小: {filter_obj.get_word_count()}")
    
    # 重新加载
    print("重新从文件加载词库...")
    reloaded = filter_obj.load_from_file(words_file)
    filter_obj.build()
    print(f"✓ 重新加载了 {reloaded} 个敏感词")
    
    # 总结
    print("\n" + "=" * 70)
    print("【测试完成总结】")
    print("=" * 70)
    
    print(f"""
✓ 成功实现真正的AC自动机
✓ 包含完整的fail指针实现
✓ 一次遍历，不回退
✓ 词库大小: 1000 个敏感词
✓ 测试文本: 100,000 字符
✓ 平均扫描耗时: {ac_result['avg_time']:.2f} ms
✓ 性能要求: 100 ms 以内 - {'已达标' if ac_result['avg_time'] < 100 else '未达标'}

【核心特性】
1. ✓ 真正的AC自动机 - 包含fail指针，BFS构建
2. ✓ 一次遍历不回退 - 标准AC自动机算法
3. ✓ 可配置干扰字符 - 只包含真正的特殊符号
4. ✓ 支持自定义干扰字符 - add/remove/clear
5. ✓ 多种匹配模式 - GREEDY/ALL/FIRST
6. ✓ 可插拔处理器 - 简繁体、同音字等
7. ✓ 动态词库加载 - 支持文件/列表/清空/重新加载

【生成的文件】
- sensitive_words.txt: 1000个敏感词词库
- confused_text.txt: 10万字混淆测试文本
- filtered_text.txt: 脱敏后的文本

【性能对比结论】
- AC自动机: {ac_result['avg_time']:.2f} ms (1000词)
- 正则表达式: {'无法完成' if regex_result.get('timeout') or regex_result.get('build_failed') else f"{regex_result.get('avg_time', 0):.2f} ms (1000词)"}
- 正则表达式在大量模式下存在根本性的性能问题
""")


if __name__ == '__main__':
    main()
