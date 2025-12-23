"""
记忆管理器 - 管理Agent的记忆和历史记录
"""

import json
import time
import asyncio
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
import redis.asyncio as redis
from sqlalchemy import create_engine, Column, String, Integer, DateTime, Text, Float
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
import asyncpg
from loguru import logger

Base = declarative_base()


class TaskRecord(Base):
    __tablename__ = "tasks"
    
    id = Column(String, primary_key=True)
    agent_id = Column(String, nullable=False)
    agent_type = Column(String, nullable=False)
    task_data = Column(Text, nullable=False)
    status = Column(String, default="pending")
    result = Column(Text)
    created_at = Column(DateTime, default=time.time)
    completed_at = Column(DateTime)
    execution_time = Column(Float)


class ThoughtRecord(Base):
    __tablename__ = "thoughts"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    task_id = Column(String, nullable=False)
    agent_id = Column(String, nullable=False)
    content = Column(Text, nullable=False)
    confidence = Column(Float, default=0.0)
    timestamp = Column(DateTime, default=time.time)


class ActionRecord(Base):
    __tablename__ = "actions"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    task_id = Column(String, nullable=False)
    agent_id = Column(String, nullable=False)
    tool_name = Column(String, nullable=False)
    parameters = Column(Text, nullable=False)
    timestamp = Column(DateTime, default=time.time)


class ObservationRecord(Base):
    __tablename__ = "observations"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    task_id = Column(String, nullable=False)
    agent_id = Column(String, nullable=False)
    content = Column(Text, nullable=False)
    success = Column(Integer, default=1)
    error_message = Column(Text)
    timestamp = Column(DateTime, default=time.time)


@dataclass
class MemoryConfig:
    """内存配置"""
    redis_url: str = "redis://localhost:6379"
    database_url: str = "postgresql+asyncpg://user:password@localhost/netrunner"
    max_memory_size: int = 1000  # 最大记忆数量
    memory_retention_time: int = 86400  # 记忆保留时间（24小时）
    enable_compression: bool = True
    enable_encryption: bool = False


class MemoryManager:
    """记忆管理器 - 管理Agent的记忆和历史记录"""
    
    def __init__(self, config: MemoryConfig):
        self.config = config
        self.redis_client: Optional[redis.Redis] = None
        self.engine = None
        self.async_session = None
        self._initialized = False
    
    async def initialize(self):
        """初始化记忆管理器"""
        if self._initialized:
            return
        
        try:
            # 初始化Redis连接
            self.redis_client = redis.from_url(
                self.config.redis_url,
                encoding="utf-8",
                decode_responses=True
            )
            
            # 测试Redis连接
            await self.redis_client.ping()
            logger.info("Redis connection established")
            
            # 初始化数据库连接
            self.engine = create_async_engine(
                self.config.database_url,
                echo=False,
                pool_size=20,
                max_overflow=0
            )
            
            self.async_session = sessionmaker(
                self.engine,
                class_=AsyncSession,
                expire_on_commit=False
            )
            
            # 创建表
            async with self.engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)
            
            logger.info("Database connection established")
            self._initialized = True
            
        except Exception as e:
            logger.error(f"Failed to initialize MemoryManager: {str(e)}")
            raise
    
    async def store_task(self, task_id: str, task_data: Dict[str, Any], agent_id: str = ""):
        """存储任务数据"""
        if not self._initialized:
            await self.initialize()
        
        try:
            # 存储到Redis（快速访问）
            task_key = f"task:{task_id}"
            task_info = {
                "id": task_id,
                "agent_id": agent_id,
                "data": task_data,
                "created_at": time.time(),
                "status": "pending"
            }
            
            await self.redis_client.setex(
                task_key,
                self.config.memory_retention_time,
                json.dumps(task_info)
            )
            
            # 存储到PostgreSQL（持久化）
            async with self.async_session() as session:
                task_record = TaskRecord(
                    id=task_id,
                    agent_id=agent_id,
                    agent_type=task_data.get("agent_type", "unknown"),
                    task_data=json.dumps(task_data),
                    status="pending"
                )
                session.add(task_record)
                await session.commit()
            
            logger.debug(f"Task {task_id} stored successfully")
            
        except Exception as e:
            logger.error(f"Failed to store task {task_id}: {str(e)}")
            raise
    
    async def store_thought(self, task_id: str, thought):
        """存储思考记录"""
        if not self._initialized:
            await self.initialize()
        
        try:
            # 存储到Redis
            thought_key = f"thought:{task_id}:{int(time.time() * 1000)}"
            thought_data = {
                "task_id": task_id,
                "content": thought.content,
                "confidence": thought.confidence,
                "timestamp": thought.timestamp
            }
            
            await self.redis_client.setex(
                thought_key,
                self.config.memory_retention_time,
                json.dumps(thought_data)
            )
            
            # 存储到PostgreSQL
            async with self.async_session() as session:
                thought_record = ThoughtRecord(
                    task_id=task_id,
                    agent_id="",  # 可以从task_id获取
                    content=thought.content,
                    confidence=thought.confidence
                )
                session.add(thought_record)
                await session.commit()
            
            logger.debug(f"Thought stored for task {task_id}")
            
        except Exception as e:
            logger.error(f"Failed to store thought for task {task_id}: {str(e)}")
            raise
    
    async def store_action(self, task_id: str, action):
        """存储行动记录"""
        if not self._initialized:
            await self.initialize()
        
        try:
            # 存储到Redis
            action_key = f"action:{task_id}:{int(time.time() * 1000)}"
            action_data = {
                "task_id": task_id,
                "tool_name": action.tool_name,
                "parameters": action.parameters,
                "timestamp": action.timestamp
            }
            
            await self.redis_client.setex(
                action_key,
                self.config.memory_retention_time,
                json.dumps(action_data)
            )
            
            # 存储到PostgreSQL
            async with self.async_session() as session:
                action_record = ActionRecord(
                    task_id=task_id,
                    agent_id="",
                    tool_name=action.tool_name,
                    parameters=json.dumps(action.parameters)
                )
                session.add(action_record)
                await session.commit()
            
            logger.debug(f"Action stored for task {task_id}")
            
        except Exception as e:
            logger.error(f"Failed to store action for task {task_id}: {str(e)}")
            raise
    
    async def store_observation(self, task_id: str, observation):
        """存储观察记录"""
        if not self._initialized:
            await self.initialize()
        
        try:
            # 存储到Redis
            obs_key = f"observation:{task_id}:{int(time.time() * 1000)}"
            obs_data = {
                "task_id": task_id,
                "content": observation.content,
                "success": observation.success,
                "error_message": observation.error_message,
                "timestamp": observation.timestamp
            }
            
            await self.redis_client.setex(
                obs_key,
                self.config.memory_retention_time,
                json.dumps(obs_data)
            )
            
            # 存储到PostgreSQL
            async with self.async_session() as session:
                obs_record = ObservationRecord(
                    task_id=task_id,
                    agent_id="",
                    content=observation.content,
                    success=1 if observation.success else 0,
                    error_message=observation.error_message
                )
                session.add(obs_record)
                await session.commit()
            
            logger.debug(f"Observation stored for task {task_id}")
            
        except Exception as e:
            logger.error(f"Failed to store observation for task {task_id}: {str(e)}")
            raise
    
    async def get_task_history(self, task_id: str) -> Dict[str, Any]:
        """获取任务历史"""
        if not self._initialized:
            await self.initialize()
        
        try:
            # 从Redis获取快速访问数据
            task_key = f"task:{task_id}"
            task_data = await self.redis_client.get(task_key)
            
            if not task_data:
                # 从PostgreSQL获取
                async with self.async_session() as session:
                    result = await session.get(TaskRecord, task_id)
                    if result:
                        task_info = {
                            "id": result.id,
                            "agent_id": result.agent_id,
                            "agent_type": result.agent_type,
                            "data": json.loads(result.task_data),
                            "status": result.status,
                            "result": json.loads(result.result) if result.result else None,
                            "created_at": result.created_at,
                            "completed_at": result.completed_at,
                            "execution_time": result.execution_time
                        }
                        return task_info
            else:
                return json.loads(task_data)
            
            return {}
            
        except Exception as e:
            logger.error(f"Failed to get task history for {task_id}: {str(e)}")
            return {}
    
    async def get_recent_tasks(self, agent_id: str = "", limit: int = 10) -> List[Dict[str, Any]]:
        """获取最近的任务"""
        if not self._initialized:
            await self.initialize()
        
        try:
            async with self.async_session() as session:
                query = session.query(TaskRecord).order_by(TaskRecord.created_at.desc()).limit(limit)
                
                if agent_id:
                    query = query.filter(TaskRecord.agent_id == agent_id)
                
                results = await session.execute(query)
                tasks = []
                
                for task in results.scalars():
                    tasks.append({
                        "id": task.id,
                        "agent_id": task.agent_id,
                        "agent_type": task.agent_type,
                        "status": task.status,
                        "created_at": task.created_at,
                        "completed_at": task.completed_at,
                        "execution_time": task.execution_time
                    })
                
                return tasks
                
        except Exception as e:
            logger.error(f"Failed to get recent tasks: {str(e)}")
            return []
    
    async def get_similar_tasks(self, current_task: Dict[str, Any], limit: int = 5) -> List[Dict[str, Any]]:
        """获取相似任务（基于任务描述和目标）"""
        if not self._initialized:
            await self.initialize()
        
        try:
            # 简单的相似度匹配 - 可以改进为使用向量数据库
            current_description = current_task.get("description", "").lower()
            current_target = current_task.get("target", "").lower()
            
            # 从Redis获取最近任务
            pattern = "task:*"
            similar_tasks = []
            
            async for key in self.redis_client.scan_iter(match=pattern, count=100):
                task_data = await self.redis_client.get(key)
                if task_data:
                    task = json.loads(task_data)
                    task_desc = task.get("data", {}).get("description", "").lower()
                    task_target = task.get("data", {}).get("target", "").lower()
                    
                    # 计算相似度（简单的关键词匹配）
                    desc_similarity = self._calculate_similarity(current_description, task_desc)
                    target_similarity = self._calculate_similarity(current_target, task_target)
                    
                    if desc_similarity > 0.3 or target_similarity > 0.5:  # 阈值
                        similar_tasks.append({
                            "task": task,
                            "similarity": max(desc_similarity, target_similarity)
                        })
            
            # 按相似度排序并返回
            similar_tasks.sort(key=lambda x: x["similarity"], reverse=True)
            return [item["task"] for item in similar_tasks[:limit]]
            
        except Exception as e:
            logger.error(f"Failed to get similar tasks: {str(e)}")
            return []
    
    def _calculate_similarity(self, text1: str, text2: str) -> float:
        """计算文本相似度（简单的词袋模型）"""
        if not text1 or not text2:
            return 0.0
        
        words1 = set(text1.split())
        words2 = set(text2.split())
        
        if not words1 or not words2:
            return 0.0
        
        intersection = words1.intersection(words2)
        union = words1.union(words2)
        
        return len(intersection) / len(union) if union else 0.0
    
    async def get_usage_stats(self) -> Dict[str, Any]:
        """获取使用统计"""
        if not self._initialized:
            await self.initialize()
        
        try:
            # 获取Redis内存使用情况
            redis_info = await self.redis_client.info()
            
            # 获取数据库统计
            async with self.async_session() as session:
                task_count = await session.query(TaskRecord).count()
                thought_count = await session.query(ThoughtRecord).count()
                action_count = await session.query(ActionRecord).count()
                observation_count = await session.query(ObservationRecord).count()
            
            return {
                "redis_memory_used": redis_info.get("used_memory_human", "Unknown"),
                "total_tasks": task_count,
                "total_thoughts": thought_count,
                "total_actions": action_count,
                "total_observations": observation_count,
                "memory_retention_hours": self.config.memory_retention_time / 3600
            }
            
        except Exception as e:
            logger.error(f"Failed to get usage stats: {str(e)}")
            return {}
    
    async def cleanup_expired_memories(self):
        """清理过期记忆"""
        if not self._initialized:
            return
        
        try:
            # Redis会自动清理过期键值
            # 清理PostgreSQL中的过期数据
            cutoff_time = time.time() - self.config.memory_retention_time
            
            async with self.async_session() as session:
                # 删除过期任务及其相关数据
                expired_tasks = await session.query(TaskRecord).filter(
                    TaskRecord.created_at < cutoff_time
                ).all()
                
                for task in expired_tasks:
                    # 删除相关的thoughts, actions, observations
                    await session.query(ThoughtRecord).filter(
                        ThoughtRecord.task_id == task.id
                    ).delete()
                    
                    await session.query(ActionRecord).filter(
                        ActionRecord.task_id == task.id
                    ).delete()
                    
                    await session.query(ObservationRecord).filter(
                        ObservationRecord.task_id == task.id
                    ).delete()
                    
                    await session.delete(task)
                
                await session.commit()
                
                if expired_tasks:
                    logger.info(f"Cleaned up {len(expired_tasks)} expired tasks")
                
        except Exception as e:
            logger.error(f"Failed to cleanup expired memories: {str(e)}")
    
    async def cleanup(self):
        """清理资源"""
        try:
            if self.redis_client:
                await self.redis_client.close()
            
            if self.engine:
                await self.engine.dispose()
            
            self._initialized = False
            logger.info("MemoryManager cleaned up")
            
        except Exception as e:
            logger.error(f"Error during cleanup: {str(e)}")


class MemoryManagerSingleton:
    """内存管理器单例"""
    
    _instance = None
    _lock = asyncio.Lock()
    
    @classmethod
    async def get_instance(cls, config: MemoryConfig = None):
        if cls._instance is None:
            async with cls._lock:
                if cls._instance is None:
                    if config is None:
                        config = MemoryConfig()
                    cls._instance = MemoryManager(config)
                    await cls._instance.initialize()
        
        return cls._instance