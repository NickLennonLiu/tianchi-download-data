#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
真实MCP客户端
基于demo_agent.py发现的正确配置和协议流程

🎯 关键成果：
- MCP服务器: http://8.153.195.170:8080/mcp  
- 用户ID: 1819385687343877
- 完整的MCP协议流程: OPTIONS → initialize → notifications/initialized → tools/call
- 成功获取30条真实应用日志数据
"""

import requests
import json
import time
import logging
from typing import Dict, List, Any, Optional

class RealMCPClient:
    """
    真实的MCP客户端，基于demo_agent.py的成功配置
    
    支持完整的MCP协议流程和真实的umodel_get_logs调用
    """
    
    def __init__(self, debug: bool = False):
        """
        初始化真实MCP客户端
        
        Args:
            debug: 启用调试日志
        """
        # 基于demo_agent.py的成功配置
        self.server_url = "http://8.153.195.170:8080/mcp"
        self.user_id = "1819385687343877"
        self.workspace = "tianchi-2025"
        self.region_id = "cn-qingdao"
        
        # 协议状态
        self.session_id = None
        self.initialized = False
        
        # HTTP头配置
        self.headers = {
            "X-User-ID": self.user_id,
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream"
        }
        
        # 可用的log_sets (从探索中发现)
        self.available_log_sets = [
            'apm.log.agent_info',  # ✅ 成功获取30条日志
            'apm.log.profile'      # 存在但数据格式不同
        ]
        
        # 统计信息
        self.stats = {
            "total_requests": 0,
            "successful_requests": 0,
            "failed_requests": 0,
            "logs_retrieved": 0
        }
        
        self.debug = debug
        self.logger = logging.getLogger(__name__)
        if debug:
            self.logger.setLevel(logging.DEBUG)
    
    def get_session_id(self) -> bool:
        """
        步骤1: 使用OPTIONS请求获取会话ID
        
        Returns:
            bool: 是否成功获取会话ID
        """
        try:
            response = requests.options(self.server_url, headers=self.headers, timeout=10)
            
            if self.debug:
                self.logger.debug(f"OPTIONS响应状态: {response.status_code}")
                self.logger.debug(f"响应headers: {dict(response.headers)}")
            
            session_id = response.headers.get('mcp-session-id')
            
            if session_id:
                self.session_id = session_id
                self.headers['mcp-session-id'] = session_id
                self.logger.info(f"✅ 会话ID获取成功: {session_id[:16]}...")
                return True
            else:
                self.logger.error("❌ 未找到mcp-session-id header")
                return False
                
        except Exception as e:
            self.logger.error(f"❌ 获取会话ID失败: {e}")
            return False
    
    def initialize_connection(self) -> bool:
        """
        步骤2: 初始化MCP连接
        
        Returns:
            bool: 是否成功初始化连接
        """
        if not self.get_session_id():
            return False
        
        try:
            # 2.1 Initialize请求
            init_payload = {
                'jsonrpc': '2.0',
                'method': 'initialize',
                'params': {
                    'protocolVersion': '2024-11-05',
                    'capabilities': {'tools': {}},
                    'clientInfo': {'name': 'real-aiops-client', 'version': '1.0'}
                },
                'id': 'init'
            }
            
            response = requests.post(
                self.server_url,
                json=init_payload,
                headers=self.headers,
                timeout=10
            )
            
            if self.debug:
                self.logger.debug(f"Initialize响应状态: {response.status_code}")
                self.logger.debug(f"Initialize响应: {response.text[:200]}...")
            
            if response.status_code != 200:
                self.logger.error(f"❌ Initialize失败: {response.status_code}")
                return False
            
            # 2.2 Initialized通知
            notify_payload = {
                'jsonrpc': '2.0',
                'method': 'notifications/initialized',
                'params': {}
            }
            
            notify_response = requests.post(
                self.server_url,
                json=notify_payload,
                headers=self.headers,
                timeout=10
            )
            
            if self.debug:
                self.logger.debug(f"Initialized通知状态: {notify_response.status_code}")
            
            self.initialized = True
            self.logger.info("✅ MCP连接初始化完成")
            return True
            
        except Exception as e:
            self.logger.error(f"❌ MCP初始化失败: {e}")
            return False
    
    def parse_sse_response(self, response_text: str) -> dict:
        """
        解析Server-Sent Events格式响应
        
        Args:
            response_text: SSE格式的响应文本
            
        Returns:
            dict: 解析后的JSON数据
        """
        try:
            response_text = response_text.strip()
            if 'event: message' in response_text and 'data: ' in response_text:
                lines = response_text.split('\n')
                for line in lines:
                    if line.startswith('data: '):
                        return json.loads(line[6:])
            return json.loads(response_text)
        except Exception as e:
            self.logger.error(f"❌ SSE解析失败: {e}")
            if self.debug:
                self.logger.debug(f"原始响应: {response_text[:300]}...")
            raise
    
    def call_tool(self, tool_name: str, arguments: dict) -> dict:
        """
        步骤3: 调用MCP工具
        
        Args:
            tool_name: 工具名称
            arguments: 工具参数
            
        Returns:
            dict: 工具调用结果
        """
        if not self.initialized and not self.initialize_connection():
            raise Exception("MCP连接初始化失败")
        
        self.stats["total_requests"] += 1
        
        try:
            payload = {
                'jsonrpc': '2.0',
                'method': 'tools/call',
                'params': {
                    'name': tool_name,
                    'arguments': arguments
                },
                'id': f'req-{int(time.time() * 1000)}'
            }
            
            if self.debug:
                self.logger.debug(f"调用工具: {tool_name}")
                self.logger.debug(f"工具参数: {json.dumps(arguments, indent=2)}")
            
            response = requests.post(
                self.server_url,
                json=payload,
                headers=self.headers,
                timeout=60
            )
            
            if self.debug:
                self.logger.debug(f"工具调用响应状态: {response.status_code}")
            
            if response.status_code == 200:
                result = self.parse_sse_response(response.text)
                
                if 'result' in result:
                    self.stats["successful_requests"] += 1
                    return result['result']
                elif 'error' in result:
                    error = result['error']
                    raise Exception(f"MCP错误 [{error.get('code')}]: {error.get('message')}")
            else:
                raise Exception(f"HTTP错误 {response.status_code}: {response.text}")
                
        except Exception as e:
            self.stats["failed_requests"] += 1
            self.logger.error(f"❌ 工具调用失败: {e}")
            raise
    
    def get_logs(self, start_time: int, end_time: int, 
                 service_filter: Optional[str] = None,
                 log_set_name: Optional[str] = None,
                 limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        获取真实的应用日志数据
        
        Args:
            start_time: 开始时间戳
            end_time: 结束时间戳
            service_filter: 服务名过滤器
            log_set_name: 指定的log_set名称，如果不指定则使用默认的成功log_set
            
        Returns:
            List[Dict[str, Any]]: 日志记录列表
        """
        if not log_set_name:
            log_set_name = 'apm.log.agent_info'  # 使用验证成功的log_set
        
        # 构建umodel_get_logs参数
        umodel_get_logs_params = {
            'workspace': self.workspace,        # 必填*
            'regionId': self.region_id,          # 必填*  
            'domain': 'apm',                     # 必填*
            'entity_set_name': 'apm.service',   # 必填*
            'log_set_name': log_set_name,        # 必填*
            'log_set_domain': 'apm',             # 必填*
            'from_time': start_time,             # 可选
            'to_time': end_time                  # 可选
        }
        
        # 添加limit参数（如果指定）
        if limit is not None:
            umodel_get_logs_params['limit'] = limit
        
        try:
            self.logger.info(f"🔍 获取日志数据 - log_set: {log_set_name}")
            
            # 调用umodel_get_logs工具
            result = self.call_tool('umodel_get_logs', umodel_get_logs_params)
            
            # 解析结果
            if 'content' in result:
                content = result['content']
                
                # 解析日志数据
                log_entries = []
                for item in content:
                    if isinstance(item, dict) and item.get('type') == 'text':
                        try:
                            text_data = json.loads(item.get('text', ''))
                            
                            if isinstance(text_data, dict) and 'data' in text_data:
                                logs_data = text_data['data']
                                if isinstance(logs_data, list):
                                    log_entries.extend(logs_data)
                                else:
                                    log_entries.append(logs_data)
                                    
                        except json.JSONDecodeError:
                            raw_text = item.get('text', '').strip()
                            if raw_text and raw_text not in ['[]', '{}', 'null', '']:
                                log_entries.append({
                                    'raw_log': raw_text,
                                    'log_set_source': log_set_name
                                })
                
                # 应用服务过滤器
                if service_filter and log_entries:
                    filtered_entries = []
                    for entry in log_entries:
                        if isinstance(entry, dict):
                            service = entry.get('service_name', entry.get('service', ''))
                            if service_filter.lower() in service.lower():
                                filtered_entries.append(entry)
                    log_entries = filtered_entries
                
                if log_entries:
                    self.stats["logs_retrieved"] += len(log_entries)
                    self.logger.info(f"✅ 成功获取 {len(log_entries)} 条日志记录")
                    if self.debug:
                        services = set()
                        for entry in log_entries[:5]:
                            if isinstance(entry, dict):
                                service = entry.get('service_name', entry.get('service', 'unknown'))
                                services.add(service)
                        self.logger.debug(f"日志涉及服务: {list(services)}")
                    
                    return log_entries
                
                else:
                    self.logger.warning(f"⚠️ log_set {log_set_name} 无数据")
            
            else:
                self.logger.error(f"❌ 结果中没有content字段")
            
            return []
            
        except Exception as e:
            self.logger.error(f"❌ 获取日志失败: {e}")
            if self.debug:
                import traceback
                self.logger.debug(traceback.format_exc())
            return []
    
    def get_available_log_sets(self) -> List[str]:
        """
        获取可用的log_sets列表
        
        Returns:
            List[str]: 可用的log_sets
        """
        return self.available_log_sets.copy()
    
    def get_stats(self) -> Dict[str, int]:
        """
        获取客户端统计信息
        
        Returns:
            Dict[str, int]: 统计信息
        """
        return self.stats.copy()
    
    def close(self):
        """清理资源"""
        self.session_id = None
        self.initialized = False
        self.logger.info("🔄 MCP客户端已关闭")
