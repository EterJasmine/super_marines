# -*- coding: utf-8 -*-
"""
学生画像模块
基于作答记录计算知识点掌握程度
"""

from collections import defaultdict
from typing import List, Dict, Tuple
import numpy as np
from config import KNOWLEDGE_GRAPH, MASTERY_THRESHOLDS

class StudentProfile:
    """学生画像类"""
    
    def __init__(self):
        self.knowledge_mastery = defaultdict(float)
        self.problem_history = []
        self.total_problems = 0
        self.correct_problems = 0
    
    def reset(self):
        """重置学生画像"""
        self.knowledge_mastery = defaultdict(float)
        self.problem_history = []
        self.total_problems = 0
        self.correct_problems = 0
        
    def update_from_submissions(self, problem_id: str, submissions: List[Dict], 
                              knowledge_predictions: List[List[str]]) -> None:
        """根据作答记录更新学生画像"""
        problem_correct = False
        
        for i, submission in enumerate(submissions):
            if i < len(knowledge_predictions):
                kps = knowledge_predictions[i]
                is_correct = submission.get('result') == 'Accepted'
                
                if is_correct:
                    problem_correct = True
                
                # 更新知识点掌握度
                if is_correct:
                    for kp in kps:
                        if kp and kp != "未识别知识点":
                            self.knowledge_mastery[kp] = min(10.0, self.knowledge_mastery[kp] + 3.0)
                else:
                    # 非 Accepted：对预测的知识点各扣 1 分（不低于 0），并给“基础语法”+1（不超过10）
                    for kp in kps:
                        if kp and kp != "未识别知识点":
                            self.knowledge_mastery[kp] = max(0.0, self.knowledge_mastery[kp] - 1.0)
                    self.knowledge_mastery["基础语法"] = min(10.0, self.knowledge_mastery["基础语法"] + 1.0)
                        
        self.problem_history.append({
            'problem_id': problem_id,
            'submissions': submissions,
            'knowledge_predictions': knowledge_predictions,
            'correct': problem_correct
        })
        
        self.total_problems += 1
        if problem_correct:
            self.correct_problems += 1
    
    def get_mastery_level(self, kp: str) -> str:
        """获取知识点掌握程度"""
        score = self.knowledge_mastery[kp]
        
        if score >= MASTERY_THRESHOLDS["完全掌握"]:
            return "完全掌握"
        elif score >= MASTERY_THRESHOLDS["基本掌握"]:
            return "基本掌握"
        elif score >= MASTERY_THRESHOLDS["部分掌握"]:
            return "部分掌握"
        else:
            return "未掌握"
    
    def get_mastery_data(self) -> List[Dict]:
        """获取掌握度数据用于可视化"""
        data = []
        for kp in KNOWLEDGE_GRAPH:
            score = self.knowledge_mastery[kp]
            level = self.get_mastery_level(kp)
            data.append({
                'knowledge_point': kp,
                'score': score,
                'level': level
            })
        return data
    
    def get_mastery_summary(self) -> Dict:
        """获取掌握度摘要"""
        total_kps = len(KNOWLEDGE_GRAPH)
        mastered_kps = sum(1 for kp in KNOWLEDGE_GRAPH 
                          if self.get_mastery_level(kp) in ["完全掌握", "基本掌握"])
        
        return {
            'total_knowledge_points': total_kps,
            'mastered_points': mastered_kps,
            'mastery_rate': mastered_kps / total_kps if total_kps > 0 else 0,
            'total_problems': self.total_problems,
            'correct_problems': self.correct_problems,
            'accuracy_rate': self.correct_problems / self.total_problems if self.total_problems > 0 else 0
        }
    
    def get_weak_knowledge_points(self, threshold: float = 1.0) -> List[str]:
        """获取薄弱知识点"""
        return [kp for kp in KNOWLEDGE_GRAPH 
                if self.knowledge_mastery[kp] < threshold]
    
    def get_strong_knowledge_points(self, threshold: float = 2.0) -> List[str]:
        """获取强项知识点"""
        return [kp for kp in KNOWLEDGE_GRAPH 
                if self.knowledge_mastery[kp] >= threshold]
    
    def get_learning_path(self) -> List[str]:
        """获取学习路径建议"""
        # 简单的学习路径：先学基础，再学高级
        basic_kps = ["排序算法", "二分查找", "栈", "队列", "链表"]
        advanced_kps = ["动态规划", "图论", "DFS", "BFS", "贪心算法"]
        
        path = []
        
        # 先推荐未掌握的基础知识点
        for kp in basic_kps:
            if self.get_mastery_level(kp) in ["未掌握", "部分掌握"]:
                path.append(kp)
        
        # 再推荐未掌握的高级知识点
        for kp in advanced_kps:
            if self.get_mastery_level(kp) in ["未掌握", "部分掌握"]:
                path.append(kp)
        
        return path[:5]  # 返回前5个建议

class RecommendationEngine:
    """推荐引擎"""
    
    def __init__(self, student_profile: StudentProfile):
        self.student_profile = student_profile
        from config import RECOMMENDATION_CONFIG
        self.config = RECOMMENDATION_CONFIG
    
    def review_mode_recommendations(self, problems: List[Dict], top_n: int = None) -> List[Dict]:
        """复习模式推荐：优先推荐未掌握知识点"""
        top_n = top_n or self.config['review_mode_top_n']
        
        # 获取未掌握的知识点
        unmastered_kps = [
            kp for kp in KNOWLEDGE_GRAPH 
            if self.student_profile.get_mastery_level(kp) in ["未掌握", "部分掌握"]
        ]
        
        if not unmastered_kps:
            return []
        
        # 找出包含未掌握知识点的题目
        candidates = []
        for problem in problems:
            problem_kps = problem.get('predicted_knowledge_points', [])
            if any(kp in unmastered_kps for kp in problem_kps):
                # 计算其他知识点的平均掌握度
                other_kps = [kp for kp in problem_kps if kp not in unmastered_kps]
                if other_kps:
                    avg_mastery = np.mean([
                        self.student_profile.knowledge_mastery[kp] 
                        for kp in other_kps
                    ])
                else:
                    avg_mastery = 0
                
                # 计算目标知识点数量
                target_kps = [kp for kp in problem_kps if kp in unmastered_kps]
                
                candidates.append({
                    'problem': problem,
                    'target_kps': target_kps,
                    'avg_mastery': avg_mastery,
                    'target_count': len(target_kps),
                    'score': len(target_kps) * 0.7 + avg_mastery * 0.3
                })
        
        # 按分数降序排序
        candidates.sort(key=lambda x: x['score'], reverse=True)
        return candidates[:top_n]
    
    def learning_mode_recommendations(self, problems: List[Dict], top_n: int = None) -> List[Dict]:
        """学习模式推荐：推荐可学知识点路径"""
        top_n = top_n or self.config['learning_mode_top_n']
        
        # 获取已掌握和未掌握的知识点
        mastered_kps = [
            kp for kp in KNOWLEDGE_GRAPH 
            if self.student_profile.get_mastery_level(kp) in ["完全掌握", "基本掌握"]
        ]
        
        learnable_kps = [
            kp for kp in KNOWLEDGE_GRAPH 
            if self.student_profile.get_mastery_level(kp) in ["未掌握", "部分掌握"]
        ]
        
        candidates = []
        for problem in problems:
            problem_kps = problem.get('predicted_knowledge_points', [])
            if any(kp in learnable_kps for kp in problem_kps):
                # 检查前置知识点是否已掌握
                prerequisite_kps = [kp for kp in problem_kps if kp not in learnable_kps]
                prerequisite_met = all(kp in mastered_kps for kp in prerequisite_kps)
                
                if prerequisite_met:
                    learnable_problem_kps = [kp for kp in problem_kps if kp in learnable_kps]
                    candidates.append({
                        'problem': problem,
                        'learnable_kps': learnable_problem_kps,
                        'learnable_count': len(learnable_problem_kps),
                        'score': len(learnable_problem_kps)
                    })
        
        # 按可学知识点数量排序
        candidates.sort(key=lambda x: x['score'], reverse=True)
        return candidates[:top_n]
    
    def get_personalized_recommendations(self, problems: List[Dict], mode: str = 'review') -> List[Dict]:
        """获取个性化推荐"""
        if mode == 'review':
            return self.review_mode_recommendations(problems)
        elif mode == 'learning':
            return self.learning_mode_recommendations(problems)
        else:
            return []
