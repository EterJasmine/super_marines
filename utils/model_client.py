# -*- coding: utf-8 -*-
"""
模型客户端模块
封装7B模型API调用，支持重试和错误处理
"""

import requests
import json
import time
import random
from typing import List, Dict, Optional
from config import API_URL, API_KEY, MODEL_NAME, MAX_TOKENS, TEMPERATURE, TIMEOUT, DEMO_CONFIG

class ModelClient:
    """7B模型客户端"""
    
    def __init__(self, api_url: str = None, api_key: str = None):
        self.api_url = api_url or API_URL
        self.api_key = api_key or API_KEY
        self.session = requests.Session()
        headers = {'Content-Type': 'application/json'}
        if self.api_key:
            headers['Authorization'] = f'Bearer {self.api_key}'
        self.session.headers.update(headers)
        
    def call_model(self, prompt: str, max_tokens: int = None, temperature: float = None) -> str:
        """
        调用7B模型API
        
        Args:
            prompt: 输入提示词
            max_tokens: 最大生成token数
            temperature: 温度参数
            
        Returns:
            模型生成的文本
        """
        if DEMO_CONFIG['enable_mock_mode']:
            return self._mock_call(prompt)
            
        try:
            # 检查API URL是否使用OpenAI格式
            if "/chat/completions" in self.api_url:
                data = {
                    "model": MODEL_NAME,
                    "messages": [{"role": "user", "content": prompt}],
                    "max_tokens": max_tokens or MAX_TOKENS,
                    "temperature": temperature or TEMPERATURE,
                    "stream": False
                }
            else:
                data = {
                    "model": MODEL_NAME,
                    "prompt": prompt,
                    "max_tokens": max_tokens or MAX_TOKENS,
                    "temperature": temperature or TEMPERATURE,
                    "stream": False
                }
            
            response = self.session.post(
                self.api_url,
                json=data,
                timeout=TIMEOUT
            )
            response.raise_for_status()
            
            result = response.json()
            
            # 处理不同的响应格式
            if "/chat/completions" in self.api_url:
                return result.get("choices", [{}])[0].get("message", {}).get("content", "").strip()
            else:
                return result.get("text", "").strip()
            
        except requests.exceptions.RequestException as e:
            print(f"API调用失败: {e}")
            return self._mock_call(prompt)
        except Exception as e:
            print(f"模型调用异常: {e}")
            return self._mock_call(prompt)
    
    def _mock_call(self, prompt: str) -> str:
        """模拟API调用，用于演示"""
        time.sleep(DEMO_CONFIG['mock_delay'])
        
        # 根据提示词内容返回模拟结果
        if "Kruskal" in prompt or "最小生成树" in prompt:
            return "Kruskal算法 并查集 图论"
        elif "Prim" in prompt:
            return "Prim算法 图论 贪心算法"
        elif "动态规划" in prompt or "lcs" in prompt:
            return "动态规划 递归 字符串处理"
        elif "二分查找" in prompt or "binary_search" in prompt:
            return "二分查找 排序算法 数学"
        elif "DFS" in prompt or "深度优先" in prompt:
            return "DFS 递归 图论"
        elif "BFS" in prompt or "广度优先" in prompt:
            return "BFS 队列 图论"
        else:
            # 随机返回一些知识点
            from config import KNOWLEDGE_GRAPH
            kps = random.sample(KNOWLEDGE_GRAPH, random.randint(1, 3))
            return " ".join(kps)
    
    def batch_predict(self, prompts: List[str], delay: float = 0.5) -> List[str]:
        """
        批量预测，支持限速
        
        Args:
            prompts: 提示词列表
            delay: 请求间隔（秒）
            
        Returns:
            预测结果列表
        """
        results = []
        for i, prompt in enumerate(prompts):
            if i > 0:
                time.sleep(delay)
            result = self.call_model(prompt)
            results.append(result)
        return results

class KnowledgePredictor:
    """知识点预测器"""
    
    def __init__(self, model_client: ModelClient):
        self.model_client = model_client
        from config import KNOWLEDGE_GRAPH
        self.knowledge_graph = KNOWLEDGE_GRAPH
    
    def recommend_problems_from_pta(self, knowledge_points: List[str], total_per_level: int = 3) -> List[Dict]:
        """仅保留PTA跳转链接的演示数据（删除本地解析与AI抓取）。"""
        try:
            demo = [
                {
                    'title': '栈的基本操作',
                    'difficulty': '简单',
                    'predicted_knowledge_points': ['栈','基础语法'],
                    'url': 'https://pintia.cn/problem-sets',
                    'source': 'PTA'
                },
                {
                    'title': '链表的插入与删除',
                    'difficulty': '中等',
                    'predicted_knowledge_points': ['链表'],
                    'url': 'https://pintia.cn/problem-sets',
                    'source': 'PTA'
                },
                {
                    'title': '最小生成树-Prim实现',
                    'difficulty': '困难',
                    'predicted_knowledge_points': ['Prim算法','最小生成树','图论'],
                    'url': 'https://pintia.cn/problem-sets',
                    'source': 'PTA'
                }
            ]
            return demo
        except Exception as e:
            print(f"PTA推荐失败，使用兜底: {e}")
            return []
        
        # 额外的健壮性：当AI两轮仍未产出JSON时，基于纯文本规则抽取题目
        # 设计为独立函数，便于将来替换
    # 删除纯文本/本地解析逻辑，简化为固定演示跳转
    
    def create_prompt(self, context: str) -> str:
        """创建知识点预测的Prompt，支持题目和代码上下文"""
        knowledge_list = " ".join(self.knowledge_graph)
        
        prompt = f"""请分析以下编程题目和代码，识别涉及哪些算法和数据结构知识点。

知识图谱：{knowledge_list}

{context}

分析要求：
1. 结合题目描述和代码实现进行综合分析
2. 识别代码中使用的主要算法和数据结构
3. 考虑题目的意图和代码的解决思路
4. 对于简单代码（如print、基本赋值），返回"基础语法"
5. 对于复杂算法，从知识图谱中选择相关知识点
6. 只返回最相关的1-3个知识点，用空格分隔
7. 如果没有明显算法特征，返回"基础语法"

示例：
- 题目：冒泡排序算法，代码：def bubble_sort(arr): ... → 排序算法
- 题目：最小生成树，代码：def kruskal(edges, n): ... → Kruskal算法
- 题目：二分查找，代码：def binary_search(nums, target): ... → 二分查找
- 题目：基础练习，代码：print("hello") → 基础语法

分析结果："""
        
        return prompt
    
    def predict_knowledge_points(self, code: str, result: str, problem_title: str = "", problem_description: str = "") -> List[str]:
        """预测单条作答的知识点，结合题目和代码内容，使用AI模型"""
        is_correct = result == 'Accepted'
        
        print(f"分析代码: {code[:100]}...")
        print(f"题目: {problem_title}")
        print(f"判题结果: {result}, 是否正确: {is_correct}")
        
        # 若判题错误，仍尝试识别知识点用于扣分逻辑；基础语法将同时加分
        
        # 使用AI模型进行知识点预测
        try:
            # 创建包含题目和代码的提示
            context = f"题目: {problem_title}\n描述: {problem_description}\n代码:\n{code}"
            prompt = self.create_prompt(context)
            
            print("调用AI模型进行知识点预测...")
            response = self.model_client.call_model(prompt)
            print(f"AI模型响应: {response}")
            
            # 解析AI响应
            knowledge_points = self._parse_ai_response(response)
            print(f"解析结果: {knowledge_points}")
            
            return knowledge_points
        except Exception as e:
            print(f"AI模型调用失败: {e}")
            # 降级到关键词匹配
            return self._fallback_keyword_matching(code, problem_title, problem_description)
    
    def _parse_ai_response(self, response: str) -> List[str]:
        """解析AI模型的响应"""
        if not response:
            return ["基础语法"]
        
        # 尝试从响应中提取知识点
        response_lower = response.lower()
        
        # 查找知识图谱中的知识点
        found_kps = []
        for kp in self.knowledge_graph:
            if kp.lower() in response_lower:
                found_kps.append(kp)
        
        # 如果找到知识点，返回前3个
        if found_kps:
            return found_kps[:3]
        
        # 如果没有找到，尝试关键词匹配
        if any(keyword in response_lower for keyword in ['sort', '排序', 'bubble', 'quick', 'merge']):
            return ["排序算法"]
        elif any(keyword in response_lower for keyword in ['binary', '二分', 'search', '查找']):
            return ["二分查找"]
        elif any(keyword in response_lower for keyword in ['graph', '图', 'tree', '树']):
            return ["图论"]
        elif any(keyword in response_lower for keyword in ['dp', 'dynamic', '动态规划']):
            return ["动态规划"]
        else:
            return ["基础语法"]
    
    def _fallback_keyword_matching(self, code: str, problem_title: str, problem_description: str) -> List[str]:
        """降级的关键词匹配方法"""
        code_lower = code.lower().strip()
        title_lower = problem_title.lower().strip()
        desc_lower = problem_description.lower().strip()
        combined_text = f"{title_lower} {desc_lower} {code_lower}"
        
        # 简单的关键词匹配作为降级方案
        if any(keyword in combined_text for keyword in ['kruskal', 'kruskal算法']):
            return ["Kruskal算法"]
        elif any(keyword in combined_text for keyword in ['prim', 'prim算法']):
            return ["Prim算法"]
        elif any(keyword in combined_text for keyword in ['sort', '排序', 'bubble', 'quick', 'merge']):
            return ["排序算法"]
        elif any(keyword in combined_text for keyword in ['binary', '二分', 'search', '查找']):
            return ["二分查找"]
        elif any(keyword in combined_text for keyword in ['graph', '图', 'tree', '树']):
            return ["图论"]
        elif any(keyword in combined_text for keyword in ['dp', 'dynamic', '动态规划']):
            return ["动态规划"]
        else:
            return ["基础语法"]
    
    def analyze_code_quality(self, code: str, problem_title: str = "") -> Dict[str, any]:
        """使用AI分析代码质量"""
        try:
            context = f"题目: {problem_title}\n代码:\n{code}"
            prompt = f"""请分析以下代码的质量，从以下方面进行评估：

{context}

评估维度：
1. 代码可读性 (1-10分)
2. 算法效率 (1-10分) 
3. 代码规范性 (1-10分)
4. 错误处理 (1-10分)
5. 代码复杂度 (1-10分)

请严格按照以下格式输出：
可读性: X分
效率: X分
规范性: X分
错误处理: X分
复杂度: X分
建议: [具体的改进建议，每行一个建议]

分析结果："""
            
            response = self.model_client.call_model(prompt)
            print(f"代码质量分析AI响应: {response}")
            result = self._parse_quality_response(response)
            print(f"解析后的结果: {result}")
            return result
            
        except Exception as e:
            print(f"代码质量分析失败: {e}")
            return {
                "readability": 5,
                "efficiency": 5,
                "standard": 5,
                "error_handling": 5,
                "complexity": 5,
                "suggestions": ["AI分析暂时不可用，请检查代码质量"]
            }
    
    def _parse_quality_response(self, response: str) -> Dict[str, any]:
        """解析代码质量分析响应"""
        result = {
            "readability": 5,
            "efficiency": 5,
            "standard": 5,
            "error_handling": 5,
            "complexity": 5,
            "suggestions": []
        }
        
        if not response:
            return result
        
        # 使用正则表达式提取分数
        import re
        
        # 提取可读性分数
        readability_match = re.search(r'可读性.*?(\d+)分', response)
        if readability_match:
            result["readability"] = int(readability_match.group(1))
        
        # 提取效率分数
        efficiency_match = re.search(r'效率.*?(\d+)分', response)
        if efficiency_match:
            result["efficiency"] = int(efficiency_match.group(1))
        
        # 提取规范性分数
        standard_match = re.search(r'规范性.*?(\d+)分', response)
        if standard_match:
            result["standard"] = int(standard_match.group(1))
        
        # 提取错误处理分数
        error_handling_match = re.search(r'错误处理.*?(\d+)分', response)
        if error_handling_match:
            result["error_handling"] = int(error_handling_match.group(1))
        
        # 提取复杂度分数
        complexity_match = re.search(r'复杂度.*?(\d+)分', response)
        if complexity_match:
            result["complexity"] = int(complexity_match.group(1))
        
        # 提取改进建议
        suggestions = []
        
        # 查找建议部分 - 改进正则表达式
        suggestion_patterns = [
            r'建议[：:]\s*(.+?)(?=\n\n|\n\d+\.|$)',
            r'改进建议[：:]\s*(.+?)(?=\n\n|\n\d+\.|$)',
            r'最后，建议改进\s*(.+?)(?=\n\n|\n\d+\.|$)',
            r'建议改进\s*(.+?)(?=\n\n|\n\d+\.|$)',
            r'建议[：:]\s*([^。]+。)',
            r'改进[：:]\s*([^。]+。)',
            r'需要改进[：:]\s*([^。]+。)'
        ]
        
        for pattern in suggestion_patterns:
            matches = re.findall(pattern, response, re.DOTALL)
            for match in matches:
                if match.strip() and len(match.strip()) > 5:  # 过滤太短的建议
                    # 清理建议内容
                    clean_suggestion = match.strip().replace('的地方：', '').replace('的地方', '')
                    if clean_suggestion and clean_suggestion not in suggestions:
                        suggestions.append(clean_suggestion)
        
        # 如果没有找到明确的建议，尝试从分析中提取
        if not suggestions:
            # 查找包含"需要"、"应该"、"建议"等关键词的句子
            suggestion_sentences = re.findall(r'[^。]*?(需要|应该|建议|可以改进|需要改进)[^。]*。', response)
            for sentence in suggestion_sentences:
                if sentence.strip():
                    suggestions.append(sentence.strip())
        
        # 如果还是没有找到，根据分数生成智能建议
        if not suggestions:
            suggestions = []
            
            # 根据各维度分数生成针对性建议
            if result["readability"] < 7:
                suggestions.append("增加代码注释和文档字符串，提高代码可读性")
            
            if result["efficiency"] < 7:
                suggestions.append("优化算法时间复杂度，考虑使用更高效的数据结构")
            
            if result["standard"] < 7:
                suggestions.append("遵循PEP8编码规范，统一代码风格")
            
            if result["error_handling"] < 7:
                suggestions.append("添加输入验证和异常处理机制")
            
            if result["complexity"] > 7:
                suggestions.append("简化代码逻辑，减少嵌套层级")
            
            # 如果还是没有建议，使用通用建议
            if not suggestions:
                suggestions = [
                    "添加输入验证和错误处理",
                    "增加代码注释提高可读性",
                    "考虑边界情况的处理",
                    "优化算法效率"
                ]
        
        result["suggestions"] = suggestions[:5]  # 最多5个建议
        
        return result
    
    def _extract_score(self, line: str) -> int:
        """从文本中提取分数"""
        import re
        match = re.search(r'(\d+)分', line)
        if match:
            return int(match.group(1))
        return None
    
    def generate_learning_suggestions(self, student_profile: Dict, weak_knowledge_points: List[str]) -> str:
        """使用AI生成个性化学习建议"""
        try:
            context = f"""
学生当前掌握情况：
{student_profile}

薄弱知识点：
{', '.join(weak_knowledge_points)}
"""
            
            prompt = f"""基于学生的学习情况，生成个性化的学习建议：

{context}

请按以下格式输出：
### 学习优先级排序
1. [知识点1] - [理由]
2. [知识点2] - [理由]

### 具体学习建议
- [建议1]
- [建议2]

### 推荐资源
- [资源1]
- [资源2]

### 练习建议
- [练习建议1]
- [练习建议2]

学习建议："""
            
            response = self.model_client.call_model(prompt)
            print(f"学习建议AI响应: {response}")
            return response if response else "建议：专注于薄弱知识点的练习，多做相关题目。"
            
        except Exception as e:
            print(f"学习建议生成失败: {e}")
            return "建议：专注于薄弱知识点的练习，多做相关题目。"
    
    def assess_problem_difficulty(self, problem_title: str, problem_description: str, code: str) -> Dict[str, any]:
        """使用AI评估题目难度"""
        try:
            context = f"题目: {problem_title}\n描述: {problem_description}\n代码:\n{code}"
            prompt = f"""请评估以下编程题目的难度：

{context}

请从以下维度评估：
1. 算法复杂度 (1-10分)
2. 实现难度 (1-10分)
3. 思维难度 (1-10分)
4. 综合难度等级 (简单/中等/困难)

请按以下格式输出：
算法复杂度: X分
实现难度: X分
思维难度: X分
综合难度: [简单/中等/困难]
适合人群: [初学者/中级/高级]

评估结果："""
            
            response = self.model_client.call_model(prompt)
            print(f"题目难度评估AI响应: {response}")
            result = self._parse_difficulty_response(response)
            print(f"解析后的结果: {result}")
            return result
            
        except Exception as e:
            print(f"难度评估失败: {e}")
            return {
                "algorithm_complexity": 5,
                "implementation_difficulty": 5,
                "thinking_difficulty": 5,
                "overall_difficulty": "中等",
                "target_audience": "中级"
            }
    
    def _parse_difficulty_response(self, response: str) -> Dict[str, any]:
        """解析难度评估响应"""
        result = {
            "algorithm_complexity": 5,
            "implementation_difficulty": 5,
            "thinking_difficulty": 5,
            "overall_level": 5,
            "overall_difficulty": "中等",
            "target_audience": "中级",
            "suggestions": []
        }
        
        if not response:
            return result
        
        # 使用正则表达式提取分数
        import re
        
        # 提取算法复杂度分数
        algorithm_match = re.search(r'算法复杂度.*?(\d+)分', response)
        if algorithm_match:
            result["algorithm_complexity"] = int(algorithm_match.group(1))
        
        # 提取实现难度分数
        implementation_match = re.search(r'实现难度.*?(\d+)分', response)
        if implementation_match:
            result["implementation_difficulty"] = int(implementation_match.group(1))
        
        # 提取思维难度分数
        thinking_match = re.search(r'思维难度.*?(\d+)分', response)
        if thinking_match:
            result["thinking_difficulty"] = int(thinking_match.group(1))
        
        # 提取综合难度等级
        difficulty_match = re.search(r'综合难度[：:]\s*([简单|中等|困难]+)', response)
        if difficulty_match:
            result["overall_difficulty"] = difficulty_match.group(1)
        
        # 提取适合人群
        audience_match = re.search(r'适合人群[：:]\s*([^\\n]+)', response)
        if audience_match:
            result["target_audience"] = audience_match.group(1).strip()
        
        # 计算整体难度分数
        scores = [result["algorithm_complexity"], result["implementation_difficulty"], result["thinking_difficulty"]]
        result["overall_level"] = sum(scores) // len(scores)
        
        # 提取学习建议
        suggestions = []
        
        # 查找建议部分
        if '建议' in response or '学习' in response:
            # 尝试提取建议内容
            suggestion_patterns = [
                r'建议[：:]\s*(.+?)(?=\n|$)',
                r'学习建议[：:]\s*(.+?)(?=\n|$)',
                r'推荐[：:]\s*(.+?)(?=\n|$)'
            ]
            
            for pattern in suggestion_patterns:
                matches = re.findall(pattern, response, re.DOTALL)
                for match in matches:
                    if match.strip():
                        suggestions.append(match.strip())
        
        # 如果没有找到明确的建议，生成默认建议
        if not suggestions:
            difficulty_level = result["overall_level"]
            if difficulty_level <= 3:
                suggestions = [
                    "这是一个基础题目，适合初学者练习",
                    "建议先掌握基本语法和数据结构",
                    "可以多做类似的简单题目巩固基础"
                ]
            elif difficulty_level <= 6:
                suggestions = [
                    "这是一个中等难度的题目",
                    "建议先复习相关算法知识",
                    "可以分步骤解决，先理解思路再实现"
                ]
            else:
                suggestions = [
                    "这是一个高难度题目，需要扎实的基础",
                    "建议先掌握前置知识再挑战",
                    "可以寻求老师或同学的帮助"
                ]
        
        result["suggestions"] = suggestions[:3]  # 最多3个建议
        
        return result
    
    def generate_personalized_learning_path(self, student_profile: Dict, learning_goals: List[str]) -> List[Dict]:
        """使用AI生成个性化学习路径"""
        try:
            context = f"""
学生当前掌握情况：
{student_profile}

学习目标：
{', '.join(learning_goals)}
"""
            
            prompt = f"""基于学生的学习情况和目标，生成个性化的学习路径：

{context}

请生成3-5个学习阶段，每个阶段包含：
1. 阶段名称
2. 学习内容
3. 练习题目类型
4. 预期时间
5. 学习重点

请按以下格式输出：
阶段1: [阶段名称]
内容: [学习内容]
练习: [练习题目类型]
时间: [预期时间]
重点: [学习重点]

学习路径："""
            
            response = self.model_client.call_model(prompt)
            print(f"学习路径AI响应: {response}")
            result = self._parse_learning_path_response(response)
            print(f"解析后的结果: {result}")
            return result
            
        except Exception as e:
            print(f"学习路径生成失败: {e}")
            return [
                {
                    "stage": "基础巩固",
                    "content": "复习薄弱知识点",
                    "practice": "基础练习题",
                    "time": "1-2周",
                    "focus": "掌握基本概念"
                }
            ]
    
    def _parse_learning_path_response(self, response: str) -> List[Dict]:
        """解析学习路径响应"""
        stages = []
        if not response:
            return stages
        
        lines = response.split('\n')
        current_stage = {}
        
        for line in lines:
            if line.startswith('阶段') and ':' in line:
                if current_stage:
                    stages.append(current_stage)
                current_stage = {"stage": line.split(':', 1)[1].strip()}
            elif line.startswith('内容:') and current_stage:
                current_stage["content"] = line.split(':', 1)[1].strip()
            elif line.startswith('练习:') and current_stage:
                current_stage["practice"] = line.split(':', 1)[1].strip()
            elif line.startswith('时间:') and current_stage:
                current_stage["time"] = line.split(':', 1)[1].strip()
            elif line.startswith('重点:') and current_stage:
                current_stage["focus"] = line.split(':', 1)[1].strip()
        
        if current_stage:
            stages.append(current_stage)
        
        return stages if stages else [
            {
                "stage": "基础巩固",
                "content": "复习薄弱知识点",
                "practice": "基础练习题",
                "time": "1-2周",
                "focus": "掌握基本概念"
            }
        ]
    
    def batch_predict_submissions(self, submissions: List[Dict]) -> List[List[str]]:
        """批量预测作答知识点"""
        prompts = []
        for submission in submissions:
            code = submission.get('code', '')
            result = submission.get('result', 'Unknown')
            prompt = self.create_prompt(code, result)
            prompts.append(prompt)
        
        responses = self.model_client.batch_predict(prompts)
        
        results = []
        for response in responses:
            predicted_kps = []
            response_words = response.split()
            
            for word in response_words:
                for kp in self.knowledge_graph:
                    if kp in word or word in kp:
                        if kp not in predicted_kps:
                            predicted_kps.append(kp)
            
            if not predicted_kps:
                for kp in self.knowledge_graph:
                    if any(word in kp for word in response_words):
                        predicted_kps.append(kp)
            
            results.append(predicted_kps if predicted_kps else ["未识别知识点"])
        
        return results

