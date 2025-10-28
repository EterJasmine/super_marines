from flask import Flask, render_template, request, jsonify, send_file
import json
import sqlite3
import requests
import time
import os
from datetime import datetime
from collections import Counter, defaultdict
import pandas as pd
import numpy as np
try:
    from pptx import Presentation
    from pptx.util import Inches
    PPTX_AVAILABLE = True
except ImportError:
    PPTX_AVAILABLE = False
    print("警告: python-pptx未安装，PPT导出功能将不可用")
import io
import base64
from utils.model_client import ModelClient, KnowledgePredictor
from utils.student_profile import StudentProfile, RecommendationEngine
from config import API_URL, API_KEY, KNOWLEDGE_GRAPH, PROBLEM_BANK, KNOWLEDGE_DETAILS

app = Flask(__name__)

# 配置已从config.py导入

# 使用导入的类，删除重复定义

# 初始化组件
model_client = ModelClient(API_URL, API_KEY)
predictor = KnowledgePredictor(model_client)
student_profile = StudentProfile()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/upload_problem', methods=['POST'])
def upload_problem():
    """上传题目和作答数据"""
    try:
        data = request.json
        problem_id = data.get('problem_id', f'P{int(time.time())}')
        title = data.get('title', '未命名题目')
        description = data.get('description', '')
        submissions = data.get('submissions', [])
        
        # 预测每条作答的知识点
        knowledge_predictions = []
        for submission in submissions:
            code = submission.get('code', '')
            result = submission.get('result', 'Unknown')
            kps = predictor.predict_knowledge_points(code, result, title, description)
            knowledge_predictions.append(kps)
        
        # 聚合为题目标签
        all_kps = []
        for kps in knowledge_predictions:
            all_kps.extend(kps)
        counter = Counter(all_kps)
        problem_tags = [kp for kp, _ in counter.most_common(3)]
        
        problem_data = {
            'problem_id': problem_id,
            'title': title,
            'description': description,
            'submissions': submissions,
            'knowledge_predictions': knowledge_predictions,
            'predicted_knowledge_points': problem_tags
        }
        
        # 更新学生画像
        student_profile.update_from_submissions(problem_id, submissions, knowledge_predictions)
        
        # 添加调试信息
        print(f"学生画像更新后:")
        for item in student_profile.get_mastery_data():
            if item['score'] > 0:
                print(f"  {item['knowledge_point']}: {item['score']} 分")
        
        return jsonify({
            'success': True,
            'problem_data': problem_data,
            'student_profile': student_profile.get_mastery_data()
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/get_recommendations', methods=['GET'])
def get_recommendations():
    """获取推荐题目（闯关模式：包含复习与学习）"""
    try:
        mode = request.args.get('mode', 'review')
        mastery_data = student_profile.get_mastery_data()

        # 评分阈值基于10分制
        weak_knowledge_points = [item['knowledge_point'] for item in mastery_data 
                                if item['score'] < 5.0 and item['knowledge_point'] != '基础语法']
        strong_knowledge_points = [item['knowledge_point'] for item in mastery_data if item['score'] >= 8.0]

        # 从PTA经由大模型获取题单（优先），否则退化到内置题库
        def fetch_from_pta(kps, per_level=3):
            recs = predictor.recommend_problems_from_pta(kps, total_per_level=per_level)
            return recs

        # 兜底：从本地题库按知识点和难度抽题
        def filter_bank_by(kps, difficulty=None, limit=3):
            selected = []
            for pb in PROBLEM_BANK:
                if kps and not any(kp in pb.get('predicted_knowledge_points', []) for kp in kps):
                    continue
                if difficulty and pb.get('difficulty') != difficulty:
                    continue
                selected.append(pb)
            return selected[:limit]

        # 基于最近一次作答的知识点，粗略估计难度
        def infer_last_difficulty() -> str:
            try:
                if not student_profile.problem_history:
                    return '中等'
                last = student_profile.problem_history[-1]
                all_kps = []
                for kps in last.get('knowledge_predictions', []):
                    all_kps.extend([kp for kp in kps if kp and kp != '未识别知识点'])
                tag_set = set(all_kps)
                hard_kps = {'动态规划','图论','Kruskal算法','Prim算法','最小生成树'}
                easy_kps = {'基础语法','栈','队列'}
                if tag_set & hard_kps:
                    return '困难'
                if tag_set & easy_kps:
                    return '简单'
                return '中等'
            except Exception:
                return '中等'

        problems = []

        if mode == 'review':
            # 复习模块：按薄弱知识点从PTA取题（简单→中等→困难各3）
            problems = fetch_from_pta(weak_knowledge_points, per_level=3)
            if not problems:
                last_diff = infer_last_difficulty()
                problems = filter_bank_by(weak_knowledge_points, last_diff, 3)
        else:
            # 学习模块：不限定知识点，简单/中等/困难各3
            problems = fetch_from_pta([], per_level=3)
            if not problems:
                stage_easy = filter_bank_by(None, '简单', 3)
                stage_medium = filter_bank_by(None, '中等', 3)
                stage_hard = filter_bank_by(None, '困难', 3)
                problems = stage_easy + stage_medium + stage_hard

        # 兜底
        if not problems:
            problems = PROBLEM_BANK[:3]

        # 直接返回题目列表（按难度已排序），并附上模块信息，便于前端一个“闯关模式”中两个模块使用
        normalized_problems = []
        for p in problems:
            item = dict(p)
            if not item.get('source'):
                item['source'] = 'LOCAL'
            if not item.get('url'):
                item['url'] = ''
            normalized_problems.append(item)

        recommendations = [{
            'problem': item,
            'module': 'review' if mode == 'review' else 'learning'
        } for item in normalized_problems]

        return jsonify({
            'success': True,
            'recommendations': recommendations,
            'student_profile': student_profile.get_mastery_data()
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

# 删除导出演示PPT接口

@app.route('/api/get_knowledge_graph', methods=['GET'])
def get_knowledge_graph():
    """生成知识图谱（节点包含掌握度，边为主题关联）"""
    try:
        mastery = {item['knowledge_point']: item['score'] for item in student_profile.get_mastery_data()}
        # 统计出现过的知识点（是否已练习过）
        practiced_set = set()
        try:
            for rec in getattr(student_profile, 'problem_history', []) or []:
                for klist in rec.get('knowledge_predictions', []) or []:
                    for kp in klist:
                        if kp:
                            practiced_set.add(kp)
        except Exception:
            pass
        # 分层：基础数据结构/高级结构/算法类别
        layer_map = {}
        # 视觉分类：用于颜色编码
        category_map = {}
        for kp in KNOWLEDGE_GRAPH:
            if kp in {'数组','链表','队列','栈','哈希表','二叉树','树'}:
                layer_map[kp] = '基础数据结构'
                category_map[kp] = '基础数据结构'
            elif kp in {'堆','图论','字典树','红黑树'}:
                layer_map[kp] = '高级结构'
                category_map[kp] = '基础数据结构'
            elif kp in {'排序算法','快速排序','归并排序','堆排序','搜索','二分查找','动态规划','图算法','DFS','BFS','拓扑排序','贪心算法','字符串处理','Kruskal算法','Prim算法','Dijkstra','并查集','最小生成树'}:
                layer_map[kp] = '算法类别'
                # 细分颜色分类
                if kp in {'DFS','BFS','拓扑排序','搜索','二分查找','图算法','图论'}:
                    category_map[kp] = '搜索与遍历算法'
                elif kp in {'排序算法','快速排序','归并排序','堆排序','贪心算法','Dijkstra','Kruskal算法','Prim算法','最小生成树'}:
                    category_map[kp] = '优化算法'
                elif kp in {'动态规划'}:
                    category_map[kp] = '动态规划相关'
                else:
                    category_map[kp] = '优化算法'
            else:
                layer_map[kp] = '其他'
                category_map[kp] = '其他'
        # 关联边（简化）：从“基础/高级”指向“算法类别”的代表性主题
        edges = []
        def add(a,b):
            if a in KNOWLEDGE_GRAPH and b in KNOWLEDGE_GRAPH:
                edges.append((a,b))
        # 基础→算法
        add('数组','排序算法'); add('数组','搜索'); add('链表','搜索');
        add('队列','BFS'); add('栈','DFS'); add('哈希表','搜索'); add('二叉树','二分查找');
        # 高级→算法
        add('堆','堆排序'); add('图论','图算法'); add('字典树','字符串处理'); add('红黑树','搜索');
        # 算法内部关联
        add('图算法','DFS'); add('图算法','BFS'); add('图算法','Dijkstra'); add('图算法','拓扑排序');
        add('最小生成树','Kruskal算法'); add('最小生成树','Prim算法'); add('Kruskal算法','并查集');
        add('排序算法','快速排序'); add('排序算法','归并排序'); add('排序算法','堆排序')
        # 额外指向关系（前置/应用）
        add('DFS','拓扑排序')
        add('哈希表','字符串处理')
        add('最小生成树','Prim算法'); add('Prim算法','Kruskal算法')

        # 中心节点，增强布局（不计入掌握度）
        center_id = '算法体系'
        nodes = []
        nodes.append({'id': center_id, 'name': center_id, 'value': 0.0, 'layer': '其他', 'category': '其他'})
        # 知识点简短说明与应用
        short_desc = {
            'DFS': '深度优先搜索',
            'BFS': '广度优先搜索',
            '拓扑排序': '有向无环图线性序',
            '哈希表': 'O(1) 期望查找',
            '链表': '指针串联线性结构',
            '栈': '后进先出',
            '队列': '先进先出',
            '二叉树': '最多两个孩子的树',
            '图论': '顶点-边模型',
            '最小生成树': '连通图最小权值生成树',
            'Kruskal算法': '按边权并查集合并',
            'Prim算法': '类似 Dijkstra 的扩展法',
            'Dijkstra': '单源最短路(非负权)',
            '排序算法': '对序列进行有序排列',
            '快速排序': '分治+基准',
            '归并排序': '分治+归并',
            '堆排序': '利用堆选择',
            '动态规划': '最优子结构+重叠子问题',
            '字符串处理': '匹配/编辑/哈希',
            '搜索': '在空间中查找解',
            '二分查找': '有序序列对半查找',
        }
        app_desc = {
            'DFS': '应用：迷宫、拓扑排序',
            '哈希表': '应用：缓存、唯一性判断',
            '最小生成树': '应用：网络连通/布线',
            '二分查找': '应用：界值/答案搜索',
            '动态规划': '应用：LIS/背包/路径计数',
            '字符串处理': '应用：去重/计数/匹配',
            '图论': '应用：路网/社交关系',
            '快速排序': '应用：大规模排序',
            '归并排序': '应用：外部排序/稳定',
            '堆排序': '应用：实时 TopK',
            'Dijkstra': '应用：导航最短路',
        }
        for kp in KNOWLEDGE_GRAPH:
            score = round(mastery.get(kp, 0.0), 2)
            # 学习优先级：分数越低优先级越高
            if score < 3:
                priority = '高'
            elif score < 5:
                priority = '中'
            else:
                priority = '低'
            
            # 从详细配置获取信息
            detail = KNOWLEDGE_DETAILS.get(kp, {})
            nodes.append({
                'id': kp,
                'name': kp,
                'value': score,
                'layer': layer_map.get(kp, '其他'),
                'category': category_map.get(kp, '其他'),
                'desc': detail.get('desc', short_desc.get(kp, '')),
                'applications': detail.get('app', app_desc.get(kp, '')),
                'tips': detail.get('tips', ''),
                'difficulty': detail.get('difficulty', '未知'),
                'prerequisite': detail.get('prerequisite', []),
                'priority': priority,
                'practiced': kp in practiced_set
            })
        links = []
        for a, b in edges:
            if a in KNOWLEDGE_GRAPH and b in KNOWLEDGE_GRAPH:
                links.append({'source': a, 'target': b})
        # 根据前置依赖关系添加更多边
        for kp in KNOWLEDGE_GRAPH:
            detail = KNOWLEDGE_DETAILS.get(kp, {})
            prereqs = detail.get('prerequisite', [])
            for prereq in prereqs:
                if prereq in KNOWLEDGE_GRAPH:
                    # 检查是否已存在该边
                    if not any(l.get('source') == prereq and l.get('target') == kp for l in links):
                        links.append({'source': prereq, 'target': kp})
        
        # 中心连接到主模块/核心主题
        for hub in ['图算法','排序算法','动态规划','图论']:
            if hub in KNOWLEDGE_GRAPH:
                links.append({'source': center_id, 'target': hub})
        # 学习路径（虚线箭头）
        learning_path = ['链表','栈','队列','哈希表','二叉树','图论','最小生成树']
        for i in range(len(learning_path)-1):
            a, b = learning_path[i], learning_path[i+1]
            if a in KNOWLEDGE_GRAPH and b in KNOWLEDGE_GRAPH:
                links.append({'source': a, 'target': b, 'dashed': True, 'color': '#FA8C16'})
        return jsonify({'success': True, 'nodes': nodes, 'links': links})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/get_challenge_set', methods=['GET'])
def get_challenge_set():
    """生成闯关模式题单：按知识点提供 简单/中等/困难 各若干道模拟题。
    入参：
      - knowledge_points: 逗号分隔的知识点（可选，不传则从薄弱知识点中选）
      - per_level: 每个难度数量（默认 2）
    返回：
      {
        success: true,
        challenges: {
          easy: [ {title, description, knowledge_points, difficulty} ],
          medium: [...],
          hard: [...]
        }
      }
    """
    try:
        raw_kps = request.args.get('knowledge_points', '').strip()
        per_level = int(request.args.get('per_level', '2'))
        if raw_kps:
            target_kps = [s.strip() for s in raw_kps.split(',') if s.strip()]
        else:
            # 从画像中选薄弱知识点（<5 分），最多取 4 个
            mastery = student_profile.get_mastery_data()
            weak = [m['knowledge_point'] for m in mastery if m['score'] < 5.0]
            target_kps = weak[:4] if weak else KNOWLEDGE_GRAPH[:4]

        def mock_item(kp: str, difficulty: str, idx: int) -> dict:
            base_title = {
                '简单': f"{kp}·入门练习 #{idx}",
                '中等': f"{kp}·综合练习 #{idx}",
                '困难': f"{kp}·进阶挑战 #{idx}"
            }[difficulty]
            base_desc_map = {
                '数组': '给定一组整数，完成基本的遍历与统计。',
                '链表': '实现单链表的插入、删除与查找。',
                '队列': '用两个栈实现队列，支持入队出队。',
                '栈': '判断括号是否匹配。',
                '哈希表': '统计字符串中不同字符的个数。',
                '二叉树': '二叉树的先序/中序/后序遍历。',
                'DFS': '在迷宫网格中寻找从起点到终点的一条路径。',
                'BFS': '求网格最短步数路径。',
                '拓扑排序': '给定依赖关系，输出可行的拓扑序。',
                '最小生成树': '给定加权无向图，构造最小生成树。',
                'Kruskal算法': '使用并查集按边权选边生成MST。',
                'Prim算法': '从任意起点逐步扩展生成MST。',
                'Dijkstra': '单源最短路径，输出到各点的距离。',
                '排序算法': '对数组进行排序并输出前k小。',
                '快速排序': '手写快速排序并输出排序结果。',
                '归并排序': '手写归并排序并统计逆序对。',
                '堆排序': '用大顶堆对数组进行排序。',
                '二分查找': '在有序数组中查找目标的左右边界。',
                '动态规划': '求解最长上升子序列的长度。',
            }
            base_desc = base_desc_map.get(kp, f"围绕 {kp} 完成一道练习题。")
            # 难度增强提示
            if difficulty == '中等':
                detail = '请考虑边界与鲁棒性，时间复杂度需达标。'
            elif difficulty == '困难':
                detail = '在保证正确的前提下，优化时间/空间复杂度，并通过大数据规模。'
            else:
                detail = '完成核心功能并通过基础样例即可。'
            return {
                'title': base_title,
                'description': f"{base_desc} {detail}",
                'knowledge_points': [kp],
                'difficulty': difficulty,
                'source': 'CHALLENGE'
            }

        sets = {'easy': [], 'medium': [], 'hard': []}
        for kp in target_kps:
            for i in range(1, per_level+1):
                sets['easy'].append(mock_item(kp, '简单', i))
                sets['medium'].append(mock_item(kp, '中等', i))
                sets['hard'].append(mock_item(kp, '困难', i))

        # 控制每个难度不超过 12 道
        for k in sets:
            sets[k] = sets[k][:12]

        return jsonify({'success': True, 'challenges': sets, 'target_knowledge_points': target_kps})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/reset_profile', methods=['POST'])
def reset_profile():
    """重置学生画像"""
    try:
        student_profile.reset()
        return jsonify({'success': True, 'message': '学生画像已重置'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/analyze_code_quality', methods=['POST'])
def analyze_code_quality():
    """分析代码质量"""
    try:
        data = request.get_json()
        code = data.get('code', '')
        problem_title = data.get('title', '')
        
        quality_analysis = predictor.analyze_code_quality(code, problem_title)
        return jsonify({'success': True, 'analysis': quality_analysis})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/generate_learning_suggestions', methods=['POST'])
def generate_learning_suggestions():
    """生成个性化学习建议"""
    try:
        data = request.get_json()
        weak_knowledge_points = data.get('weak_knowledge_points', [])
        
        mastery_data = student_profile.get_mastery_data()
        suggestions = predictor.generate_learning_suggestions(mastery_data, weak_knowledge_points)
        
        return jsonify({'success': True, 'suggestions': suggestions})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/assess_problem_difficulty', methods=['POST'])
def assess_problem_difficulty():
    """评估题目难度"""
    try:
        data = request.get_json()
        problem_title = data.get('title', '')
        problem_description = data.get('description', '')
        code = data.get('code', '')
        
        difficulty_assessment = predictor.assess_problem_difficulty(problem_title, problem_description, code)
        return jsonify({'success': True, 'assessment': difficulty_assessment})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/generate_learning_path', methods=['POST'])
def generate_learning_path():
    """生成个性化学习路径"""
    try:
        data = request.get_json()
        learning_goals = data.get('learning_goals', [])
        
        mastery_data = student_profile.get_mastery_data()
        learning_path = predictor.generate_personalized_learning_path(mastery_data, learning_goals)
        
        return jsonify({'success': True, 'learning_path': learning_path})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/load_sample_data', methods=['GET'])
def load_sample_data():
    """加载示例数据"""
    sample_data = {
        "problem_id": "P001",
        "title": "最小生成树算法实现",
        "description": "请实现Kruskal或Prim算法求解最小生成树问题",
        "submissions": [
            {
                "user": "student1",
                "code": "def kruskal(edges, n):\n    edges.sort()\n    parent = list(range(n))\n    def find(x):\n        if parent[x] != x:\n            parent[x] = find(parent[x])\n        return parent[x]\n    mst = []\n    for w, u, v in edges:\n        if find(u) != find(v):\n            parent[find(u)] = find(v)\n            mst.append((w, u, v))\n    return mst",
                "result": "Accepted"
            },
            {
                "user": "student2", 
                "code": "def prim(graph):\n    n = len(graph)\n    mst = []\n    visited = [False] * n\n    visited[0] = True\n    while len(mst) < n - 1:\n        min_edge = float('inf')\n        u, v = -1, -1\n        for i in range(n):\n            if visited[i]:\n                for j in range(n):\n                    if not visited[j] and graph[i][j] < min_edge:\n                        min_edge = graph[i][j]\n                        u, v = i, j\n        if u != -1:\n            mst.append((u, v, min_edge))\n            visited[v] = True\n    return mst",
                "result": "Accepted"
            },
            {
                "user": "student3",
                "code": "def wrong_algorithm():\n    return 'not implemented'",
                "result": "Wrong Answer"
            }
        ]
    }
    
    return jsonify(sample_data)

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
