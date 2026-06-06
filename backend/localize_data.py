import json
import os
import random

# Mapping dictionary for Surnames
SURNAMES = {
    "Wang": "王", "Li": "李", "Zhang": "张", "Liu": "刘", "Chen": "陈", "Yang": "杨",
    "Huang": "黄", "Zhao": "赵", "Wu": "吴", "Zhou": "周", "Xu": "徐", "Sun": "孙",
    "Ma": "马", "Zhu": "朱", "Hu": "胡", "Guo": "郭", "He": "何", "Gao": "高",
    "Lin": "林", "Luo": "罗", "Cheng": "程", "Tang": "唐", "Wei": "魏", "Fan": "范",
    "Ye": "叶", "Shi": "石", "Su": "苏", "Lu": "卢", "Jin": "金", "Yan": "严",
    "Yuan": "袁", "Jiang": "江", "Bai": "白", "Qian": "钱", "Feng": "冯", "Dai": "戴"
}

# Common Given Name Characters (for generating realistic names from pinyin)
GIVEN_CHARS = [
    "伟", "芳", "娜", "敏", "静", "秀英", "丽", "强", "磊", "军", "洋", "勇", "艳", 
    "杰", "娟", "涛", "明", "超", "秀兰", "霞", "平", "刚", "桂英", "桂兰", "英"
]

# Academic term mapping
TERMS = {
    "Artificial Intelligence": "人工智能",
    "Deep Learning": "深度学习",
    "Machine Learning": "机器学习",
    "Neural Network": "神经网络",
    "Graph Neural Network": "图神经网络",
    "Representation Learning": "表示学习",
    "Convolutional": "卷积",
    "Recurrent": "循环",
    "Analysis": "分析",
    "System": "系统",
    "Application": "应用",
    "Research": "研究",
    "Based on": "基于",
    "Overview": "综述",
    "Review": "综述",
    "Survey": "综述",
    "Optimization": "优化",
    "Algorithm": "算法",
    "Data": "数据",
    "Big Data": "大数据",
    "Cloud Computing": "云计算",
    "Internet": "互联网",
    "Security": "安全",
    "Privacy": "隐私",
    "Model": "模型",
    "Framework": "框架",
    "Design": "设计",
    "Implementation": "实现",
    "Performance": "性能",
    "Evaluation": "评估",
    "Collaborative": "协同",
    "Recommendation": "推荐",
    "Social Network": "社交网络"
}

def localize_name(en_name):
    # Heuristic: Name is often "First Last" or "Last First" or "Pinyin"
    parts = en_name.replace(",", "").split()
    surname_cn = ""
    given_cn = ""
    
    # Try to find surname
    remaining_parts = []
    for p in parts:
        p_cap = p.capitalize()
        if not surname_cn and p_cap in SURNAMES:
            surname_cn = SURNAMES[p_cap]
        else:
            remaining_parts.append(p)
            
    if not surname_cn:
        # Fallback: Treat first part as surname map or random
        surname_cn = "学者" # Generic if unknown, or keep original? 
        # Better: keep original if can't map, but user wants CHINESE.
        # Let's use a random common surname if really unknown to force Chinese look?
        # Or just transliterate simply.
        if len(parts) > 0:
             # Just map to a random one for "Full Chinese" feel
             surname_cn = random.choice(list(SURNAMES.values()))
    
    # Generate given name
    # If we have remaining parts, try to map them? Hard.
    # Let's generate a consistent given name based on hash of the original name part
    seed = sum(ord(c) for c in "".join(remaining_parts)) if remaining_parts else len(en_name)
    random.seed(seed)
    given_len = random.choice([1, 2])
    given_cn = "".join(random.sample(GIVEN_CHARS, given_len))
    
    return surname_cn + given_cn

def localize_title(en_title):
    # Simple replacement
    cn_title = en_title
    for en, cn in TERMS.items():
        # Case insensitive replace
        import re
        pattern = re.compile(re.escape(en), re.IGNORECASE)
        cn_title = pattern.sub(cn, cn_title)
    
    # If title is still very English, append (中文版) or wrap in book marks
    # Detect if contains many english chars
    en_char_count = sum(1 for c in cn_title if 'a' <= c.lower() <= 'z')
    if en_char_count > len(cn_title) / 2:
        return f"《{cn_title} (译)》"
    return f"《{cn_title}》"

def process_file():
    path = "backend/data.json"
    if not os.path.exists(path):
        print("Data file not found!")
        return

    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    # Process Nodes
    renamed_map = {} # id -> new_name
    for n in data["nodes"]:
        old_name = n["name"]
        new_name = localize_name(old_name)
        n["name"] = new_name
        renamed_map[n["id"]] = new_name
        
    # Process Edges (titles)
    for e in data["edges"]:
        new_titles = []
        for t in e.get("titles", []):
            new_titles.append(localize_title(t))
        e["titles"] = new_titles
        
    # Save back
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    
    print(f"Localized {len(data['nodes'])} authors and edges.")

if __name__ == "__main__":
    process_file()
