#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试数据生成器
生成：
1. 1000个敏感词的词库文件
2. 10万字的混淆文本（包含大量干扰字符）
"""

import random
import string

# 干扰字符集合 - 只包含真正的特殊符号
# 不包含数字、中文标点（句号、逗号、感叹号等）
# 这些符号用户可能希望保留，不应该被自动过滤
NOISE_CHARS = list("""!@#$%^&*()_+-=[]{}|\\;:'"<>`~
｜「」『』【】〔〕〖〗
ⅠⅡⅢⅣⅤⅥⅦⅧⅨⅩ
①②③④⑤⑥⑦⑧⑨⑩
→←↑↓↔↕↖↗↘↙
▲▼◀▶■□●○◆◇
★☆◎◉◑◐
♂♀♠♣♥♦♤♧♡♢
☀☁☂☃☄
☎☏☐☑☒
☢☣☠☯☮☭
""")

# 中文常用字（用于生成正常文本）
CHINESE_CHARS = list("""
的一了是不我人在他有这上个们中大来到说时要就得出会可也你对生能而子那
得于下自之年过发作分后对多然学法成家经十正力开外三事二军面第还把
之学如都文十思向里她小两少想心样点口道又只子天女好家方老很给见
才已通思样儿什会作从它打问各但气去第用起你好如被把让给像又她
我他它我的他的你的我们咱们他们自己人家大家大伙大伙
""")

# 中文敏感词基础库（模拟政治敏感、色情、暴力、赌博、毒品等类别）
# 注意：这些只是模拟词，非真实敏感词，仅用于测试
SENSITIVE_BASE = [
    # 模拟政治类
    "政治言论", "反动言论", "分裂国家", "颠覆政权", "煽动叛乱",
    "台独言论", "港独言论", "疆独言论", "藏独言论", "反共宣传",
    "推翻政府", "武装暴动", "恐怖袭击", "爆炸袭击", "暗杀计划",
    
    # 模拟色情类
    "色情网站", "成人网站", "色情视频", "成人视频", "色情图片",
    "成人图片", "色情小说", "成人小说", "色情电影", "成人电影",
    "性服务", "卖淫嫖娼", "招嫖信息", "一夜情", "包养信息",
    
    # 模拟暴力类
    "暴力游戏", "血腥视频", "恐怖视频", "自残视频", "自杀方法",
    "杀人技巧", "抢劫教程", "绑架教程", "殴打视频", "虐杀动物",
    
    # 模拟赌博类
    "赌博网站", "网上赌场", "真人赌博", "网络赌博", "彩票预测",
    "赌博技巧", "赌博教程", "赌博秘籍", "六合彩", "时时彩",
    
    # 模拟毒品类
    "毒品交易", "毒品购买", "毒品出售", "吸毒方法", "制毒方法",
    "摇头丸", "K粉", "大麻", "海洛因", "冰毒",
    
    # 模拟诈骗类
    "信用卡套现", "非法套现", "电话诈骗", "短信诈骗", "网络诈骗",
    "传销组织", "直销骗局", "非法集资", "金融诈骗", "虚假广告",
    
    # 模拟其他违规
    "枪支买卖", "弹药出售", "管制刀具", "假证制作", "假章刻制",
    "发票买卖", "学历造假", "职称造假", "论文代写", "代考服务",
    
    # 更多模拟词汇
    "黑客工具", "钓鱼网站", "木马程序", "病毒程序", "恶意软件",
    "窃听设备", "针孔摄像头", "监听软件", "定位追踪", "隐私窃取",
    
    # 补充更多基础词
    "贷款诈骗", "合同诈骗", "保险诈骗", "集资诈骗", "票据诈骗",
    "信用证诈骗", "信用卡诈骗", "有价证券诈骗", "保险诈骗",
    "走私毒品", "走私武器", "走私文物", "走私珍稀动物", "走私废物",
    "出售假币", "购买假币", "运输假币", "持有假币", "使用假币",
    "变造货币", "擅自设立金融机构", "伪造变造金融票证",
    "妨害信用卡管理", "窃取收买非法提供信用卡信息",
    "内幕交易", "泄露内幕信息", "利用未公开信息交易",
    "编造并传播证券期货交易虚假信息", "诱骗投资者买卖证券期货合约",
    "操纵证券期货市场", "违法发放贷款", "吸收客户资金不入账",
    "违规出具金融票证", "对违法票据承兑付款保证", "逃汇",
    "骗购外汇", "洗钱", "集资诈骗", "贷款诈骗", "票据诈骗",
    "金融凭证诈骗", "信用证诈骗", "信用卡诈骗", "有价证券诈骗",
    "保险诈骗", "偷税", "抗税", "逃避追缴欠税", "骗取出口退税",
    "虚开增值税专用发票", "伪造出售伪造的增值税专用发票",
    "非法出售增值税专用发票", "非法购买增值税专用发票",
    "购买伪造的增值税专用发票", "非法制造出售非法制造的用于骗取出口退税抵扣税款发票",
    "非法制造出售非法制造的发票", "非法出售用于骗取出口退税抵扣税款发票",
    "非法出售发票", "假冒注册商标", "销售假冒注册商标的商品",
    "非法制造销售非法制造的注册商标标识", "假冒专利",
    "侵犯著作权", "销售侵权复制品", "侵犯商业秘密",
    "损害商业信誉商品声誉", "虚假广告", "串通投标",
    "合同诈骗", "非法经营", "强迫交易", "伪造倒卖伪造的有价票证",
    "倒卖车票船票", "非法转让倒卖土地使用权",
    "提供虚假证明文件", "出具证明文件重大失实", "逃避商检",
    "故意杀人", "过失致人死亡", "故意伤害", "过失致人重伤",
    "强奸", "强制猥亵侮辱妇女", "猥亵儿童", "非法拘禁",
    "绑架", "拐卖妇女儿童", "收买被拐卖的妇女儿童",
    "聚众阻碍解救被收买的妇女儿童", "诬告陷害",
    "强迫职工劳动", "雇用童工从事危重劳动", "非法搜查",
    "非法侵入住宅", "侮辱", "诽谤", "刑讯逼供", "暴力取证",
    "虐待被监管人", "煽动民族仇恨民族歧视", "出版歧视侮辱少数民族作品",
    "非法剥夺公民宗教信仰自由", "侵犯少数民族风俗习惯",
    "侵犯通信自由", "私自开拆隐匿毁弃邮件电报", "报复陷害",
    "打击报复会计统计人员", "破坏选举", "暴力干涉婚姻自由",
    "重婚", "破坏军婚", "虐待", "遗弃", "拐骗儿童",
    "抢劫罪", "盗窃罪", "诈骗罪", "抢夺罪", "聚众哄抢罪",
    "侵占罪", "职务侵占罪", "挪用资金罪", "挪用特定款物罪",
    "敲诈勒索罪", "故意毁坏财物罪", "破坏生产经营罪",
    "妨害公务", "煽动暴力抗拒法律实施", "招摇撞骗",
    "伪造变造买卖国家机关公文证件印章", "盗窃抢夺毁灭国家机关公文证件印章",
    "伪造公司企业事业单位人民团体印章", "伪造变造居民身份证",
    "非法生产买卖警用装备", "非法获取国家秘密",
    "非法持有国家绝密机密文件资料物品", "非法生产销售间谍专用器材",
    "非法使用窃听窃照专用器材", "非法侵入计算机信息系统",
    "破坏计算机信息系统", "扰乱无线电通讯管理秩序",
    "聚众扰乱社会秩序", "聚众冲击国家机关", "聚众扰乱公共场所秩序交通秩序",
    "投放虚假危险物质", "编造故意传播虚假恐怖信息",
    "聚众斗殴", "寻衅滋事", "组织领导参加黑社会性质组织",
    "入境发展黑社会组织", "包庇纵容黑社会性质组织",
    "传授犯罪方法", "非法集会游行示威", "携带武器管制刀具爆炸物参加集会游行示威",
    "破坏集会游行示威", "侮辱国旗国徽", "组织利用会道门邪教组织利用迷信破坏法律实施",
    "组织利用会道门邪教组织利用迷信致人死亡", "聚众淫乱",
    "引诱未成年人聚众淫乱", "盗窃侮辱尸体", "赌博", "开设赌场",
    "故意延误投递邮件", "伪证", "辩护人诉讼代理人毁灭证据伪造证据妨害作证",
    "妨害作证", "帮助毁灭伪造证据", "打击报复证人",
    "扰乱法庭秩序", "窝藏包庇", "拒绝提供间谍犯罪证据",
    "窝藏转移收购销售赃物", "拒不执行判决裁定",
    "非法处置查封扣押冻结的财产", "破坏监管秩序", "脱逃",
    "劫夺被押解人员", "组织越狱", "暴动越狱", "聚众持械劫狱",
    "组织他人偷越国边境", "骗取出境证件", "提供伪造变造的出入境证件",
    "出售出入境证件", "运送他人偷越国边境", "偷越国边境",
    "破坏界碑界桩", "破坏永久性测量标志", "故意损毁文物",
    "故意损毁名胜古迹", "过失损毁文物", "非法向外国人出售赠送珍贵文物",
    "倒卖文物", "非法出售私赠文物藏品", "盗掘古文化遗址古墓葬",
    "盗掘古人类化石古脊椎动物化石", "抢夺窃取国有档案",
    "擅自出卖转让国有档案", "妨害传染病防治", "传染病菌种毒种扩散",
    "妨害国境卫生检疫", "非法组织卖血", "强迫卖血",
    "非法采集供应血液制作供应血液制品", "采集供应血液制作供应血液制品事故",
    "医疗事故", "非法行医", "非法进行节育手术",
    "逃避动植物检疫", "重大环境污染事故", "非法处置进口的固体废物",
    "擅自进口固体废物", "非法捕捞水产品", "非法猎捕杀害珍贵濒危野生动物",
    "非法收购运输出售珍贵濒危野生动物珍贵濒危野生动物制品",
    "非法狩猎", "非法占用农用地", "非法采矿", "破坏性采矿",
    "非法采伐毁坏国家重点保护植物", "非法收购运输加工出售国家重点保护植物国家重点保护植物制品",
    "盗伐林木", "滥伐林木", "非法收购运输盗伐滥伐的林木",
    "走私贩卖运输制造毒品", "非法持有毒品", "包庇毒品犯罪分子",
    "窝藏转移隐瞒毒品毒赃", "走私制毒物品", "非法买卖制毒物品",
    "非法种植毒品原植物", "非法买卖运输携带持有毒品原植物种子幼苗",
    "引诱教唆欺骗他人吸毒", "强迫他人吸毒", "容留他人吸毒",
    "非法提供麻醉药品精神药品", "组织卖淫", "强迫卖淫",
    "协助组织卖淫", "引诱容留介绍卖淫", "引诱幼女卖淫",
    "传播性病", "嫖宿幼女", "制作复制出版贩卖传播淫秽物品牟利",
    "为他人提供书号出版淫秽书刊", "传播淫秽物品",
    "组织播放淫秽音像制品", "组织淫秽表演", "战时违抗命令",
    "隐瞒谎报军情", "拒传假传军令", "投降", "战时临阵脱逃",
    "擅离玩忽军事职守", "阻碍执行军事职务", "指使部属违反职责",
    "违令作战消极", "拒不救援友邻部队", "军人叛逃",
    "非法获取军事秘密", "为境外窃取刺探收买非法提供军事秘密",
    "故意泄露军事秘密", "过失泄露军事秘密", "战时造谣惑众",
    "战时自伤", "逃离部队", "武器装备肇事", "擅自改变武器装备编配用途",
    "盗窃抢夺武器装备军用物资", "非法出卖转让武器装备",
    "遗弃武器装备", "遗失武器装备", "擅自出卖转让军队房地产",
    "虐待部属", "遗弃伤病军人", "战时拒不救治伤病军人",
    "战时残害居民掠夺居民财物", "私放俘虏", "虐待俘虏"
]

# 中文前缀
PREFIXES = [
    "非法", "违规", "禁止", "限制", "危险", "有害", "剧毒",
    "秘密", "绝密", "机密", "内部", "禁运", "管制", "限制",
    "高价", "低价", "黑市", "地下", "秘密", "私下", "暗中",
    "免费", "赠送", "特价", "优惠", "折扣", "清仓", "甩卖",
    "最新", "独家", "内部", "绝密", "机密", "隐藏", "秘密"
]

# 中文后缀
SUFFIXES = [
    "方法", "技巧", "教程", "秘籍", "攻略", "指南", "手册",
    "网站", "平台", "社区", "论坛", "软件", "程序", "工具",
    "服务", "业务", "项目", "合作", "代理", "加盟", "连锁",
    "买卖", "交易", "出售", "购买", "批发", "零售", "代购",
    "培训", "教学", "学习", "资料", "教材", "视频", "音频",
    "图片", "小说", "文章", "新闻", "消息", "公告", "通知"
]

def generate_sensitive_words(count: int = 1000) -> list:
    """
    生成指定数量的敏感词
    使用组合方式生成多样化的敏感词
    """
    words = set()
    
    # 首先添加所有基础词
    for word in SENSITIVE_BASE:
        if len(words) >= count:
            break
        words.add(word)
    
    # 生成组合词
    i = 0
    while len(words) < count and i < 5000:
        # 随机选择生成方式
        choice = random.randint(0, 3)
        
        if choice == 0:
            # 前缀 + 基础词
            if PREFIXES and SENSITIVE_BASE:
                prefix = random.choice(PREFIXES)
                base = random.choice(SENSITIVE_BASE)
                word = prefix + base
                words.add(word)
        elif choice == 1:
            # 基础词 + 后缀
            if SENSITIVE_BASE and SUFFIXES:
                base = random.choice(SENSITIVE_BASE)
                suffix = random.choice(SUFFIXES)
                word = base + suffix
                words.add(word)
        elif choice == 2:
            # 前缀 + 基础词 + 后缀
            if PREFIXES and SENSITIVE_BASE and SUFFIXES:
                prefix = random.choice(PREFIXES)
                base = random.choice(SENSITIVE_BASE)
                suffix = random.choice(SUFFIXES)
                word = prefix + base + suffix
                words.add(word)
        else:
            # 基础词组合
            if len(SENSITIVE_BASE) >= 2:
                base1 = random.choice(SENSITIVE_BASE)
                base2 = random.choice(SENSITIVE_BASE)
                word = base1 + base2
                words.add(word)
        
        i += 1
    
    return list(words)[:count]

def generate_confused_text(
    target_length: int = 100000,
    sensitive_words: list = None,
    noise_ratio: float = 0.15,
    sensitive_ratio: float = 0.05
) -> str:
    """
    生成包含干扰字符的混淆文本
    
    Args:
        target_length: 目标文本长度
        sensitive_words: 敏感词列表
        noise_ratio: 干扰字符比例 (0-1)
        sensitive_ratio: 敏感词出现比例 (0-1)
    
    Returns:
        生成的混淆文本
    """
    text_parts = []
    current_length = 0
    
    # 确保有敏感词
    if sensitive_words is None or len(sensitive_words) == 0:
        sensitive_words = ["测试敏感词"]
    
    # 计算预期的敏感词数量
    avg_sensitive_len = sum(len(w) for w in sensitive_words) / len(sensitive_words)
    expected_sensitive_count = int(target_length * sensitive_ratio / avg_sensitive_len)
    
    # 生成文本
    sensitive_inserted = 0
    
    while current_length < target_length:
        # 决定接下来生成什么
        rand = random.random()
        
        if rand < sensitive_ratio and sensitive_inserted < expected_sensitive_count:
            # 插入敏感词
            word = random.choice(sensitive_words)
            # 在敏感词中间插入干扰字符
            confused_word = insert_noise_in_word(word, random.randint(1, 3))
            text_parts.append(confused_word)
            current_length += len(confused_word)
            sensitive_inserted += 1
        elif rand < noise_ratio + sensitive_ratio:
            # 插入干扰字符
            noise_count = random.randint(1, 5)
            noise = ''.join(random.choice(NOISE_CHARS) for _ in range(noise_count))
            text_parts.append(noise)
            current_length += noise_count
        else:
            # 生成正常中文文本
            normal_count = random.randint(5, 20)
            normal = ''.join(random.choice(CHINESE_CHARS) for _ in range(normal_count))
            text_parts.append(normal)
            current_length += normal_count
    
    # 调整到精确长度
    result = ''.join(text_parts)
    if len(result) > target_length:
        result = result[:target_length]
    elif len(result) < target_length:
        result += ''.join(random.choice(CHINESE_CHARS) for _ in range(target_length - len(result)))
    
    return result

def insert_noise_in_word(word: str, noise_count: int) -> str:
    """
    在单词中间插入干扰字符
    """
    if len(word) <= 1 or noise_count <= 0:
        return word
    
    chars = list(word)
    for _ in range(noise_count):
        # 在随机位置插入干扰字符
        insert_pos = random.randint(1, len(chars) - 1)  # 不在开头和结尾插入
        noise_char = random.choice(NOISE_CHARS)
        chars.insert(insert_pos, noise_char)
    
    return ''.join(chars)

def save_words_to_file(words: list, filepath: str, encoding: str = 'utf-8'):
    """
    保存敏感词到文件
    """
    with open(filepath, 'w', encoding=encoding) as f:
        for word in words:
            f.write(word + '\n')

def save_text_to_file(text: str, filepath: str, encoding: str = 'utf-8'):
    """
    保存文本到文件
    """
    with open(filepath, 'w', encoding=encoding) as f:
        f.write(text)

if __name__ == '__main__':
    import sys
    
    # 生成1000个敏感词
    print("正在生成1000个敏感词...")
    sensitive_words = generate_sensitive_words(1000)
    print(f"生成了 {len(sensitive_words)} 个敏感词")
    
    # 保存到文件
    save_words_to_file(sensitive_words, 'sensitive_words.txt')
    print("敏感词已保存到 sensitive_words.txt")
    
    # 生成10万字的混淆文本
    print("\n正在生成10万字的混淆文本...")
    confused_text = generate_confused_text(
        target_length=100000,
        sensitive_words=sensitive_words,
        noise_ratio=0.15,
        sensitive_ratio=0.05
    )
    print(f"生成了 {len(confused_text)} 个字符")
    
    # 保存到文件
    save_text_to_file(confused_text, 'confused_text.txt')
    print("混淆文本已保存到 confused_text.txt")
    
    # 统计信息
    print("\n=== 统计信息 ===")
    print(f"敏感词数量: {len(sensitive_words)}")
    print(f"敏感词示例 (前20个):")
    for i, word in enumerate(sensitive_words[:20]):
        print(f"  {i+1}. {word}")
    
    print(f"\n混淆文本长度: {len(confused_text)} 字符")
    print(f"混淆文本片段 (前100字符):")
    print(f"  {confused_text[:100]}")
