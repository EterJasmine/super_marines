# 配置文件
import os

# API配置
API_URL = os.getenv('API_URL', 'http://10.10.5.59/ds7b/v1/chat/completions')
API_KEY = os.getenv('API_KEY', '')  # 此API不需要密钥

# 模型配置
MODEL_NAME = "DeepSeek-R1-Distill-Qwen-7B"
MAX_TOKENS = 512
TEMPERATURE = 0.1
TIMEOUT = 30

# 知识图谱
KNOWLEDGE_GRAPH = [
    "基础语法", "数组", "链表", "队列", "栈", "哈希表", "二叉树", "树",
    "堆", "图论", "字典树", "红黑树",
    "排序算法", "快速排序", "归并排序", "堆排序",
    "搜索", "二分查找",
    "动态规划", "图算法", "DFS", "BFS", "拓扑排序", "贪心算法", "字符串处理",
    "Kruskal算法", "Prim算法", "Dijkstra", "并查集", "最小生成树",
    "数学", "几何", "数论", "组合数学", "概率论"
]

# 知识图谱详细信息（扩展）
KNOWLEDGE_DETAILS = {
    "基础语法": {
        "desc": "编程语言基础",
        "app": "变量、控制流、函数定义",
        "tips": "必须扎实掌握，是编程的基础",
        "difficulty": "简单",
        "prerequisite": []
    },
    "数组": {
        "desc": "连续内存空间存储元素",
        "app": "矩阵运算、统计、缓存",
        "tips": "随机访问O(1)，插入删除O(n)",
        "difficulty": "简单",
        "prerequisite": ["基础语法"]
    },
    "链表": {
        "desc": "非连续内存，指针串联",
        "app": "LRU缓存、多项式运算",
        "tips": "插入删除O(1)，查找O(n)",
        "difficulty": "简单",
        "prerequisite": ["基础语法", "数组"]
    },
    "栈": {
        "desc": "后进先出(LIFO)结构",
        "app": "表达式求值、括号匹配、函数调用栈",
        "tips": "DFS、递归转迭代",
        "difficulty": "简单",
        "prerequisite": ["数组"]
    },
    "队列": {
        "desc": "先进先出(FIFO)结构",
        "app": "任务调度、消息队列、BFS",
        "tips": "双端队列deque更灵活",
        "difficulty": "简单",
        "prerequisite": ["数组"]
    },
    "哈希表": {
        "desc": "键值映射，快速查找",
        "app": "缓存、去重、索引、密码验证",
        "tips": "平均O(1)查找，冲突处理重要",
        "difficulty": "中等",
        "prerequisite": ["数组"]
    },
    "二叉树": {
        "desc": "每个节点最多两个孩子",
        "app": "表达式树、决策树、堆",
        "tips": "前中后序遍历、递归思想",
        "difficulty": "中等",
        "prerequisite": ["链表"]
    },
    "树": {
        "desc": "分层数据结构",
        "app": "文件系统、组织架构、XML/JSON",
        "tips": "与图论相关，特殊的DAG",
        "difficulty": "中等",
        "prerequisite": ["链表"]
    },
    "堆": {
        "desc": "完全二叉树，堆序性质",
        "app": "优先级队列、TopK、堆排序、任务调度",
        "tips": "最大堆、最小堆、建堆O(n)",
        "difficulty": "中等",
        "prerequisite": ["二叉树"]
    },
    "图论": {
        "desc": "节点和边的集合",
        "app": "社交网络、路网、依赖关系",
        "tips": "邻接表vs邻接矩阵",
        "difficulty": "困难",
        "prerequisite": ["链表", "哈希表"]
    },
    "字典树": {
        "desc": "Trie树，前缀树",
        "app": "字符串搜索、拼写检查、路由表",
        "tips": "空间换时间，前缀匹配",
        "difficulty": "困难",
        "prerequisite": ["树"]
    },
    "红黑树": {
        "desc": "自平衡二叉搜索树",
        "app": "C++ map、Java TreeMap",
        "tips": "保证O(logn)操作，实际工程重要",
        "difficulty": "困难",
        "prerequisite": ["二叉树", "平衡树"]
    },
    "排序算法": {
        "desc": "对序列进行有序排列",
        "app": "数据处理、索引、去重",
        "tips": "时间复杂度权衡选择",
        "difficulty": "中等",
        "prerequisite": ["数组"]
    },
    "快速排序": {
        "desc": "分治法，随机化基准",
        "app": "大规模数据排序、TopK",
        "tips": "平均O(nlogn)，最坏O(n²)",
        "difficulty": "中等",
        "prerequisite": ["排序算法", "递归"]
    },
    "归并排序": {
        "desc": "分治法，稳定排序",
        "app": "外部排序、链表排序",
        "tips": "O(nlogn)稳定，需要额外空间",
        "difficulty": "中等",
        "prerequisite": ["排序算法", "递归"]
    },
    "堆排序": {
        "desc": "利用堆选择最大/最小元素",
        "app": "实时TopK、优先级",
        "tips": "O(nlogn)原地排序",
        "difficulty": "中等",
        "prerequisite": ["堆", "排序算法"]
    },
    "搜索": {
        "desc": "在空间中查找解",
        "app": "路径规划、状态探索、AI",
        "tips": "DFS/BFS/A*等算法",
        "difficulty": "中等",
        "prerequisite": ["图论"]
    },
    "二分查找": {
        "desc": "有序序列对半查找",
        "app": "搜索、边界值、答案判定",
        "tips": "注意边界处理，O(logn)",
        "difficulty": "中等",
        "prerequisite": ["数组", "排序算法"]
    },
    "动态规划": {
        "desc": "最优子结构+重叠子问题",
        "app": "最长子序列、背包、路径计数",
        "tips": "找状态转移方程，空间优化",
        "difficulty": "困难",
        "prerequisite": ["递归", "数组"]
    },
    "图算法": {
        "desc": "图的遍历和优化",
        "app": "最短路径、连通性、网络流",
        "tips": "DFS/BFS/Dijkstra/Floyd",
        "difficulty": "困难",
        "prerequisite": ["图论", "搜索"]
    },
    "DFS": {
        "desc": "深度优先搜索",
        "app": "迷宫、回溯、拓扑排序",
        "tips": "递归实现或栈辅助",
        "difficulty": "中等",
        "prerequisite": ["图论", "递归"]
    },
    "BFS": {
        "desc": "广度优先搜索",
        "app": "最短路径、层序遍历",
        "tips": "队列辅助，适用于无权图最短路径",
        "difficulty": "中等",
        "prerequisite": ["图论", "队列"]
    },
    "拓扑排序": {
        "desc": "有向无环图的线性序",
        "app": "课程计划、依赖解析、编译优化",
        "tips": "Kahn算法、DFS反向",
        "difficulty": "中等",
        "prerequisite": ["图论", "DFS"]
    },
    "贪心算法": {
        "desc": "局部最优选择",
        "app": "区间调度、背包、哈夫曼编码",
        "tips": "证明贪心正确性",
        "difficulty": "困难",
        "prerequisite": ["动态规划"]
    },
    "字符串处理": {
        "desc": "字符串匹配和操作",
        "app": "文本搜索、编辑器、搜索引擎",
        "tips": "KMP、Trie、哈希字符串",
        "difficulty": "困难",
        "prerequisite": ["数组", "哈希表"]
    },
    "Kruskal算法": {
        "desc": "按边权并查集合并",
        "app": "网络连通、布线成本最小",
        "tips": "边排序+并查集判断环",
        "difficulty": "困难",
        "prerequisite": ["最小生成树", "并查集", "排序算法"]
    },
    "Prim算法": {
        "desc": "类似Dijkstra的扩展法",
        "app": "网络连通、布线成本最小",
        "tips": "从任意点逐步扩展",
        "difficulty": "困难",
        "prerequisite": ["最小生成树", "图论"]
    },
    "Dijkstra": {
        "desc": "单源最短路(非负权)",
        "app": "导航、路由、资源分配",
        "tips": "贪心+优先队列",
        "difficulty": "困难",
        "prerequisite": ["图论", "堆"]
    },
    "并查集": {
        "desc": "Union-Find数据结构",
        "app": "连通性判断、Kruskal、朋友圈",
        "tips": "路径压缩+按秩合并",
        "difficulty": "中等",
        "prerequisite": ["树"]
    },
    "最小生成树": {
        "desc": "连通图最小权值生成树",
        "app": "网络连通、布线、优化连接",
        "tips": "Kruskal或Prim实现",
        "difficulty": "困难",
        "prerequisite": ["图论", "贪心算法"]
    },
    "数学": {
        "desc": "数论、几何、组合",
        "app": "算法优化、密码学、计算几何",
        "tips": "质数、GCD、矩阵",
        "difficulty": "中等",
        "prerequisite": ["基础语法"]
    },
    "几何": {
        "desc": "计算几何问题",
        "app": "图形学、碰撞检测、路径规划",
        "tips": "向量运算、凸包、最近点",
        "difficulty": "困难",
        "prerequisite": ["数学"]
    },
    "数论": {
        "desc": "整数性质研究",
        "app": "密码学、哈希、整除问题",
        "tips": "质数、同余、快速幂",
        "difficulty": "困难",
        "prerequisite": ["数学"]
    },
    "组合数学": {
        "desc": "计数与组合",
        "app": "排列组合、Catalan数、概率",
        "tips": "动态规划、递归",
        "difficulty": "困难",
        "prerequisite": ["数学"]
    },
    "概率论": {
        "desc": "随机事件与概率",
        "app": "随机算法、蒙特卡洛、AI",
        "tips": "期望值、随机化算法",
        "difficulty": "困难",
        "prerequisite": ["数学"]
    }
}

# 掌握度阈值（10分制）
MASTERY_THRESHOLDS = {
    "完全掌握": 8.0,
    "基本掌握": 5.0,
    "部分掌握": 2.5,
    "未掌握": 0.0
}

# 推荐配置
RECOMMENDATION_CONFIG = {
    "review_mode_top_n": 5,
    "learning_mode_top_n": 9,
    "min_mastery_score": 0.1
}

# 数据库配置
DATABASE_URL = "sqlite:///demo.db"

# 日志配置
LOG_LEVEL = "INFO"
LOG_FILE = "app.log"

# 演示配置
DEMO_CONFIG = {
    "enable_mock_mode": False,  # 是否启用模拟模式
    "mock_delay": 1.0,  # 模拟API调用延迟（秒）
    "sample_data_path": "sample_data.json"
}


# 数据结构题库（用于复习/学习推荐）
PROBLEM_BANK = [
    {"problem_id": "DS001", "title": "栈的基本操作", "predicted_knowledge_points": ["栈", "基础语法"], "difficulty": "简单"},
    {"problem_id": "DS002", "title": "队列的基本操作", "predicted_knowledge_points": ["队列", "基础语法"], "difficulty": "简单"},
    {"problem_id": "DS003", "title": "链表的插入与删除", "predicted_knowledge_points": ["链表"], "difficulty": "中等"},
    {"problem_id": "DS004", "title": "哈希表冲突解决", "predicted_knowledge_points": ["哈希表"], "difficulty": "中等"},
    {"problem_id": "DS005", "title": "二叉树遍历", "predicted_knowledge_points": ["二叉树", "递归"], "difficulty": "中等"},
    {"problem_id": "DS006", "title": "并查集应用：连通分量", "predicted_knowledge_points": ["并查集", "图论"], "difficulty": "中等"},
    {"problem_id": "DS007", "title": "最小生成树-Prim实现", "predicted_knowledge_points": ["Prim算法", "最小生成树", "图论"], "difficulty": "困难"},
    {"problem_id": "DS008", "title": "最小生成树-Kruskal实现", "predicted_knowledge_points": ["Kruskal算法", "并查集", "最小生成树"], "difficulty": "困难"},
    {"problem_id": "DS009", "title": "二分查找的边界处理", "predicted_knowledge_points": ["二分查找", "排序算法"], "difficulty": "中等"},
    {"problem_id": "DS010", "title": "动态规划：最长上升子序列", "predicted_knowledge_points": ["动态规划"], "difficulty": "困难"}
]
