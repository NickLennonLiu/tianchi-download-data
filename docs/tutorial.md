# AIOps根因分析进阶实操教程

> **天池大赛AIOps比赛高级解题方案深度指南**
> 
> 本教程是[官方基础教程](https://github.com/alibabacloud-observability/tianchi-2025)的进阶版本，专注于深度技术细节、高级优化技巧和生产级实践。
> 
> **前置要求**：已完成基础教程，熟悉本教程基本运行流程。

---

## 教程定位

**基础教程（官方GitHub）**：环境配置、快速上手、基本运行

**本进阶教程**：深度技术解析、性能优化、生产实践

---

## 目录

- [第一部分：UModel数据获取深度解析](#第一部分umodel数据获取深度解析)
- [第二部分：根因分析方案架构详解](#第二部分根因分析方案架构详解)
- [第三部分：异常检测算法实现及建议](#第三部分异常检测算法实现)
- [第四部分：大模型Agent优化建议](#第四部分大模型agent优化建议)
- [附录](#附录)

---

## 前置知识检查

开始前，确保你已经：

- 完成[官方基础教程](https://github.com/alibabacloud-observability/tianchi-2025)
- 获取AK并成功运行过至少一个完整的根因分析案例
- 理解本教程代码的基本架构和运行流程

**本教程不会涉及到**：
- 环境配置和依赖安装
- 基本的命令行使用
- 简单的数据查询示例

**本教程重点关注**：
- UModel的高级查询技巧和性能优化
- 根因分析算法整体思路
- 异常检测实现及建议
- 大模型Agent优化建议


---

## 第一部分：UModel数据获取深度解析

> **官方文档**：[阿里云UModel用户指南](https://help.aliyun.com/zh/cms/cloudmonitor-2-0/user-guide/umodel/)  
> **重点内容**：UModel核心概念、SPL查询优化

---

### 1.1 UModel基础概念

#### 1.1.1 什么是UModel

**UModel（Unified Model，统一模型）**是阿里云监控2.0提供的**统一可观测性数据模型**，用于标准化查询和分析云上的监控数据。

特点：
- 统一接口：一套API查询指标(Metrics)、日志(Logs)、追踪(Traces)
- SPL查询语言：支持复杂的数据过滤、聚合和关联查询
- 标准化数据模型：统一的实体(Entity)和数据集(DataSet)概念

作用：
- 获取APM服务的性能指标（响应时间、错误率等）
- 查询K8s Pod的资源使用情况
- 检索错误日志和分布式追踪数据
- 为根因分析提供多维度的观测数据

> 参考：[阿里云UModel官方文档](https://help.aliyun.com/zh/cms/cloudmonitor-2-0/user-guide/umodel/)

---

#### 1.1.2 核心数据模型

**Entity（实体）**

**定义**：被监控对象的抽象表示，是查询的基本单位。

**项目使用的实体**：
- APM服务实体：`checkout`、`payment`、`cart`、`frontend`等
- K8s Pod实体：`checkout-pod-abc123`等
- ECS Instance实体：`i-xxxxxxxxxx`等

**关键属性**：
- `entity_id`：实体唯一标识符
- `domain`：实体所属域（如`apm`、`k8s`）
- `entity_set_name`：实体集名称（如`apm.service`）

#### EntitySet（实体集）

**定义**：同类实体的集合，定义了实体的类型。

**本教程中使用的实体集**：
- `apm.service`：APM服务实体集
- `k8s.pod`：K8s Pod实体集
- `acs.ecs.instance`ACS Instance实体集

#### DataSet（数据集）

**定义**：与实体关联的观测数据集合。

**三种数据集类型**：
- **MetricSet（指标集）**：时序指标数据，如响应时间、错误率、CPU使用率
- **LogSet（日志集）**：日志数据，如错误日志、访问日志
- **TraceSet（追踪集）**：分布式追踪数据，如调用链、Span详情

---

#### 1.1.3 SPL查询语言基础

SPL（Search Processing Language）是UModel的查询语言，类似SQL但专为可观测性数据优化。

**基本语法示例**：
```spl
.entity_set with(domain='apm', name='apm.service', ids=['3d8cd04cc746835a49e17e5e88ea4ff5'])
| entity-call get_golden_metrics()
```

**常用操作符**：
- `.entity_set`：选择实体集
- `entity-call`：调用实体方法获取数据
- `where`：条件过滤
- `sort`：排序
- `limit`：限制结果数量
- `stats`：聚合统计

> 💡 **提示**：SPL的高级用法和性能优化技巧将在第三部分详细介绍

---

### 1.2 项目中的UModel使用

#### 1.2.1 工具封装结构

本教程在`tools/`目录下封装了UModel的核心查询接口：

**文件组织**：
```
tools/
├── paas_entity_tools.py    # 实体查询工具
│   └── umodel_get_entities()
├── paas_data_tools.py       # 数据查询工具
│   ├── umodel_get_golden_metrics()  # 查询指标
│   ├── umodel_get_logs()            # 查询日志
│   ├── umodel_search_traces()       # 搜索追踪
│   └── umodel_get_traces()          # 获取追踪详情
├── common.py                # 通用查询函数
│   ├── create_cms_client()
│   └── execute_cms_query()
└── constants.py             # 配置常量
    ├── PROJECT_NAME
    ├── REGION_ID
    └── WORKSPACE_NAME
```

**核心查询函数**：

```python
# 📁 tools/paas_entity_tools.py
@tool
def umodel_get_entities(domain, entity_set_name, from_time, to_time):
    """获取实体列表"""
    query = f".entity_set with(domain='{domain}', name='{entity_set_name}') | entity-call get_entities()"
    return execute_cms_query(query, from_time, to_time)

# 📁 tools/paas_data_tools.py
@tool
def umodel_get_golden_metrics(domain, entity_set_name, entity_ids, from_time, to_time):
    """获取黄金指标数据"""
    query = f".entity_set with(domain='{domain}', name='{entity_set_name}', ids={entity_ids}) | entity-call get_golden_metrics()"
    return execute_cms_query(query, from_time, to_time)
```

---

#### 1.2.2 实体查询流程

在UModel中查询数据通常需要先获取实体信息，然后使用实体ID查询具体数据。本教程给出实体查询和映射机制的示例。

#### 步骤1：查询实体列表

**使用场景**：获取指定时间范围内的所有实体

**代码示例**：
```python
# 📁 tools/paas_entity_tools.py:42-132
result = umodel_get_entities.invoke({
    "domain": "apm",
    "entity_set_name": "apm.service",
    "from_time": 1726502433,
    "to_time": 1726503033
})

```
---

#### 步骤2：实体名称到ID的映射

为什么需要映射？

在实际使用中，通常知道服务名称（如"checkout"），但UModel查询需要entity_id。手动查找效率低且容易出错，因此本教程给出自动映射机制的示例代码。

**映射实现原理**：

```python
# 📁 src/agents/metric_agent.py:38-81
class MinimalMetricAgent:
    def __init__(self):
        self._service_entity_mapping = None  # 缓存映射关系
    
    def _get_service_entity_mapping(self, start_time, end_time):
        """获取服务名称到实体ID的映射"""
        
        # 1️⃣ 检查缓存
        if self._service_entity_mapping is not None:
            return self._service_entity_mapping
        
        # 2️⃣ 首次查询：获取所有服务实体
        result = umodel_get_entities.invoke({
            "domain": "apm",
            "entity_set_name": "apm.service",
            "from_time": int(start_time.timestamp()),
            "to_time": int(end_time.timestamp())
        })
        
        # 3️⃣ 构建映射表：服务名 -> entity_id
        self._service_entity_mapping = {}
        if result and not result.error and result.data:
            for item in result.data:
                service_name = item['service']
                entity_id = item['__entity_id__']
                self._service_entity_mapping[service_name] = entity_id
        
        return self._service_entity_mapping
```

**映射使用示例**：

```python
# 📁 src/agents/metric_agent.py:304-333
def _try_fetch_apm_golden_metrics(self, service_name, start_time, end_time):
    """使用映射机制获取APM指标"""
    
    # 获取服务实体映射（首次查询会建立映射，后续使用缓存）
    service_mapping = self._get_service_entity_mapping(start_time, end_time)
    
    # 检查服务是否存在
    if service_name not in service_mapping:
        self.logger.warning(f" 服务 '{service_name}' 未找到")
        return {}
    
    # 获取entity_id并查询
    entity_id = service_mapping[service_name]
    result = umodel_get_golden_metrics.invoke({
        "domain": "apm",
        "entity_set_name": "apm.service",
        "entity_ids": [entity_id],
        "from_time": int(start_time.timestamp()),
        "to_time": int(end_time.timestamp())
    })
    
    return result
```

#### 步骤3：映射缓存

**完整工作流程**：

```
用户代码：使用服务名称（如"checkout"）
    ↓
_get_service_entity_mapping()
    ↓
[首次] 调用 umodel_get_entities() 查询所有服务
    ↓
构建映射表：{"checkout": "entity_123", "payment": "entity_456", ...}
    ↓
缓存映射表（_service_entity_mapping）
    ↓
[后续] 直接从缓存返回
    ↓
获取entity_id → 使用entity_id查询指标数据
```

**对比示例**：

```python
for service in ["checkout", "payment", "cart"]:
    # 自动处理映射，代码简洁
    metrics = self._try_fetch_apm_golden_metrics(service, start_time, end_time)
```

#### 步骤4：K8s Pod映射

本教程还实现了K8s Pod名称到entity_id的映射机制：

```python
# 📁 src/agents/metric_agent.py:156-211
def _get_pod_application_mapping(self, start_ts, end_ts):
    """获取Pod到应用的映射关系"""
    
    # 查询所有K8s Pod实体
    result = umodel_get_entities.invoke({
        "domain": "k8s",
        "entity_set_name": "k8s.pod",
        "from_time": start_ts,
        "to_time": end_ts,
        "limit": 1000
    })
    
    # 构建Pod映射：应用名 -> Pod列表
    business_apps = {}
    for item in result.data:
        pod_name = item.get('name', '')
        entity_id = item.get('__entity_id__', '')
        
        # 从Pod名称提取应用名（如 "checkout-ds-6kgk6" -> "checkout"）
        app_name = self._clean_pod_name_to_service(pod_name)
        
        if app_name not in business_apps:
            business_apps[app_name] = []
        
        business_apps[app_name].append({
            'name': pod_name,
            'entity_id': entity_id
        })
    
    return {"business_apps": business_apps}
```

**Pod名称清理逻辑**：

```python
# 📁 src/agents/metric_agent.py:213-249
def _clean_pod_name_to_service(self, pod_name: str) -> str:
    """从Pod名称中提取服务名称
    
    Examples:
        'cart-ds-6kgk6' -> 'cart' (DaemonSet)
        'cart-7d8f6c4b5d-xyz12' -> 'cart' (Deployment)
        'frontend-proxy-asdfaasdf-23r23r' -> 'frontend-proxy'
    """
    import re
    
    # 模式1: DaemonSet格式 'name-ds-xxxxx'
    ds_match = re.match(r'^(.+?)-ds-[a-z0-9]+$', pod_name)
    if ds_match:
        return ds_match.group(1)
    
    # 模式2: Deployment格式 'name-xxxxxxxxx-xxxxx'
    deployment_match = re.match(r'^(.+?)-[a-z0-9]{8,}-[a-z0-9]{5}$', pod_name)
    if deployment_match:
        return deployment_match.group(1)
    
    # 模式3: 一般格式 'name-xxxxx'
    general_match = re.match(r'^(.+?)-[a-z0-9]{5,}$', pod_name)
    if general_match:
        return general_match.group(1)
    
    return pod_name
```

扩展优化：使用UModel字段查询

本教程当前使用正则表达式清理Pod名称，但UModel提供了更优雅的方案。根据[UModel实体查询文档](https://help.aliyun.com/zh/cms/cloudmonitor-2-0/user-guide/umodel-entity-query)，[实体关系查询](https://help.aliyun.com/zh/cms/cloudmonitor-2-0/user-guide/entity-relationship-query) ，可以使用字段限定查询和SPL过滤。


#### 1.2.3 数据查询流程

获取实体ID（entity_id）后，就可以查询各类观测数据了。

#### 查询指标数据

**使用场景**：获取实体的黄金指标（响应时间、错误率、吞吐量等）

**代码示例**：

```python
# 📁 tools/paas_data_tools.py:30-64
result = umodel_get_golden_metrics(
    domain="apm",
    entity_set_name="apm.service",
    entity_ids=["e95cb4b6123968b98e74c7d3dae4967a"],
    from_time=1726502433,
    to_time=1726503033
)
```

#### 查询日志数据

**使用场景**：检索错误日志、访问日志等

```python
# 📁 tools/paas_data_tools.py:68-107
result = umodel_get_logs(
    log_set_domain="apm",
    log_set_name="apm.service_log",
    entity_ids=["entity_123"],
    from_time=1726502433,
    to_time=1726503033
)
```

#### 查询追踪数据

**使用场景**：获取分布式追踪链路

```python
# 📁 tools/paas_data_tools.py:111-160
# 步骤1：搜索追踪
traces = umodel_search_traces(
    trace_set_domain="apm",
    trace_set_name="apm.trace",
    from_time=1726502433,
    to_time=1726503033
)

# 步骤2：获取详细Span信息
trace_details = umodel_get_traces(
    trace_set_domain="apm",
    trace_set_name="apm.trace",
    trace_ids=["trace_123"],
    from_time=1726502433,
    to_time=1726503033
)
```

---

#### 1.2.4 完整使用示例

#### 示例1：单服务完整查询流程

从服务名到指标数据的完整代码：

```python
from datetime import datetime
from src.agents.metric_agent import MinimalMetricAgent

# 初始化Agent
agent = MinimalMetricAgent(offline_mode=False)

# 定义时间范围
start_time = datetime.fromtimestamp(1726502433)
end_time = datetime.fromtimestamp(1726503033)

# 完整流程：自动处理实体映射和数据查询
metrics = agent._try_fetch_apm_golden_metrics(
    service_name="checkout",
    start_time=start_time,
    end_time=end_time
)

print(f"获取到 {len(metrics)} 个指标")
```

#### 示例2：批量服务查询

批量查询多个服务的指标：

```python
services = ["checkout", "payment", "cart", "frontend"]

# 方式1：使用映射机制（推荐）
for service in services:
    metrics = agent._try_fetch_apm_golden_metrics(
        service, start_time, end_time
    )
    print(f"{service}: {metrics}")

# 方式2：批量查询（更高效）
service_mapping = agent._get_service_entity_mapping(start_time, end_time)
entity_ids = [service_mapping[s] for s in services if s in service_mapping]

all_metrics = umodel_get_golden_metrics(
    domain="apm",
    entity_set_name="apm.service",
    entity_ids=entity_ids,
    from_time=int(start_time.timestamp()),
    to_time=int(end_time.timestamp())
)
```

#### 示例3：K8s Pod查询

查询K8s Pod的资源使用情况：

```python
# 获取Pod映射
pod_mapping = agent._get_pod_application_mapping(
    start_ts=int(start_time.timestamp()),
    end_ts=int(end_time.timestamp())
)

# 查询特定应用的所有Pod指标
app_name = "checkout"
if app_name in pod_mapping['business_apps']:
    pods = pod_mapping['business_apps'][app_name]
    
    for pod in pods:
        pod_metrics = umodel_get_golden_metrics(
            domain="k8s",
            entity_set_name="k8s.pod",
            entity_ids=[pod['entity_id']],
            from_time=int(start_time.timestamp()),
            to_time=int(end_time.timestamp())
        )
        print(f"Pod {pod['name']}: {pod_metrics}")
```

---

### 1.3 SPL查询优化技巧

#### 1.3.1 SPL执行原理

理解SPL的执行原理对优化查询性能至关重要。

**SPL查询执行流程**：
```
1. 查询解析 → 2. 时间范围过滤 → 3. 实体筛选 → 4. 指标聚合 → 5. 结果返回
```

**关键性能因素**：
- **时间范围**：越小越快（建议≤30分钟）
- **实体数量**：批量查询优于逐个查询
- **指标选择**：只查询必要的指标
- **聚合粒度**：粗粒度聚合更快

---

#### 1.3.2 查询模式优化

#### 模式1：批量查询 vs 逐个查询

```python
#  低效：逐个查询
for service in services:
    metrics = umodel_get_golden_metrics(
        domain="apm",
        entity_set_name="apm.service",
        entity_ids=[service],  # 单个实体
        from_time=start_time,
        to_time=end_time
    )

# 高效：批量查询
metrics = umodel_get_golden_metrics(
    domain="apm",
    entity_set_name="apm.service",
    entity_ids=services,  # 所有实体一次查询
    from_time=start_time,
    to_time=end_time
)
```

**性能提升**：批量查询可减少90%的网络开销。

---

#### 模式2：时间窗口分段查询

```python
# 对于长时间范围（>1小时），分段查询更稳定
def query_with_time_windows(entity_ids, start_time, end_time, window_size=1800):
    """分段查询，每段30分钟"""
    results = []
    current = start_time
    
    while current < end_time:
        window_end = min(current + window_size, end_time)
        
        data = umodel_get_golden_metrics(
            domain="apm",
            entity_set_name="apm.service",
            entity_ids=entity_ids,
            from_time=current,
            to_time=window_end
        )
        results.append(data)
        current = window_end
    
    return merge_results(results)
```

**模式3：SPL层面过滤优化**

```python
# 📁 tools/paas_data_tools.py:30-64
# 本教程中的实现：在SPL层面过滤，而非在Python层面

@tool
def umodel_get_golden_metrics(
    domain: str,
    entity_set_name: str,
    entity_ids: Optional[List[str]] = None,
    from_time: Union[str, int],
    to_time: Union[str, int],
):
    """
    SPL查询会自动优化：
    1. 时间范围在数据库层过滤
    2. 实体ID使用索引查询
    3. 指标按需加载
    """
    # 构建SPL查询
    entity_ids_param = _build_entity_ids_param(entity_ids)
    
    query = f""".entity_set with(domain='{domain}', name='{entity_set_name}'{entity_ids_param}) 
    | entity-call get_golden_metrics()"""
    
    return execute_cms_query(query, from_time, to_time)
```

---



### 1.4 扩展与进阶

相比较其他可观测平台，用户需要手动的对云原生多源数据进行关联融合，UModel目标是提供让用户、机器和模型可以自动的理解实体环境的完整的、多模态的上下文信息。本教程给出核心的UModel查询功能示例，选手可以通过深入的了解UModel以后把更完整的Context给到模型做分析：


**应用场景**：探索可用的EntitySet类型、字段定义和数据模型

根据[UModel查询文档](https://help.aliyun.com/zh/cms/cloudmonitor-2-0/user-guide/umodel-query)和[高阶接口文档](https://help.aliyun.com/zh/cms/cloudmonitor-2-0/user-guide/high-order-interface-overview)，UModel提供了Schema查询能力，可用于动态发现和理解数据模型。

#### 1.4.1 UModel查询基础

**用途**：查询知识图谱的元数据定义（Schema），而非具体实例数据。

**基础语法**：

```spl
-- 查询所有EntitySet定义
.umodel 
| where kind = 'entity_set' 
| limit 10
```

**文档引用**：
> "UModel 查询的目标是知识图谱的元数据，而非具体的实体实例"

来源：[UModel查询 - 概述](https://help.aliyun.com/zh/cms/cloudmonitor-2-0/user-guide/umodel-query)

#### 1.4.2 实际应用示例

**场景1：探索可用的EntitySet**

```python
#  以下为扩展建议，基于UModel官方文档

# 查询APM域下的所有EntitySet
query = """.umodel 
| where kind = 'entity_set' 
  and json_extract_scalar(metadata, '$.domain') = 'apm'
| extend 
    name = json_extract_scalar(metadata, '$.name'),
    description = json_extract_scalar(metadata, '$.description.zh_cn')
| project name, description
| limit 20
"""
```

**文档引用**：
> "UModel 数据采用 JSON 结构存储，需要使用 json_extract_scalar 函数进行字段提取"

来源：[UModel查询 - JSON路径提取](https://help.aliyun.com/zh/cms/cloudmonitor-2-0/user-guide/umodel-query)

**场景2：查询EntitySet的字段定义**

```python
# 查询apm.service的字段定义
query = """.umodel 
| where kind = 'entity_set' 
  and json_extract_scalar(metadata, '$.name') = 'apm.service'
| extend 
    fields = json_extract(spec, '$.fields'),
    primary_keys = json_extract(spec, '$.primary_key_fields')
| project fields, primary_keys
"""
```

**场景3：统计EntitySet数量**

```python
# 按域统计EntitySet数量
query = """.umodel 
| where kind = 'entity_set'
| extend domain = json_extract_scalar(metadata, '$.domain')
| stats entity_count = count() by domain
| sort entity_count desc
"""
```

**文档引用**：
> "支持聚合分析，可以按域统计EntitySet数量，分析字段复杂度"

来源：[UModel查询 - 聚合分析](https://help.aliyun.com/zh/cms/cloudmonitor-2-0/user-guide/umodel-query)

#### 1.4.3 高阶接口模式

根据[高阶接口文档](https://help.aliyun.com/zh/cms/cloudmonitor-2-0/user-guide/high-order-interface-overview)，UModel提供了两种高阶接口模式：

**1. 表模式（Phase 1）**

**特点**：
- 类似传统数据库的表查询
- 适合结构化数据查询
- 支持SQL风格的操作

**文档引用**：
> "表模式提供类似数据库表的查询接口，适合结构化数据的查询和分析"

来源：[表模式文档](https://help.aliyun.com/zh/cms/cloudmonitor-2-0/user-guide/phase-1-table-mode)

**2. 对象模式（Phase 2）**

**特点**：
- 面向对象的查询方式
- 支持服务发现
- 提供丰富的方法列表

**文档引用**：
> "对象模式提供面向对象的查询接口，支持服务发现和方法调用"

来源：[对象模式 - 服务发现](https://help.aliyun.com/zh/cms/cloudmonitor-2-0/user-guide/phase-2-object-mode-service-discovery)

#### 1.4.4 应用价值

**对选手的价值**：

1. **动态发现可用数据**
   - 无需查阅文档，直接查询可用的EntitySet
   - 了解每个EntitySet的字段定义
   - 发现新的数据源

2. **数据模型理解**
   - 理解实体之间的关系
   - 了解数据的存储结构
   - 优化查询策略

3. **调试和验证**
   - 验证EntitySet是否存在
   - 检查字段定义是否符合预期
   - 排查查询问题

**参考文档**：
- [UModel查询](https://help.aliyun.com/zh/cms/cloudmonitor-2-0/user-guide/umodel-query) - Schema查询基础
- [高阶接口概览](https://help.aliyun.com/zh/cms/cloudmonitor-2-0/user-guide/high-order-interface-overview) - 表模式和对象模式

---

## 第二部分：根因分析方案架构详解

> **本教程实现**：`src/enhanced_agent.py`, `src/aiops_engine/`  


---

### 2.1 本教程实际架构：双模式根因分析

#### 2.1.1 整体架构设计

本教程及代码提供初步的**双模式根因分析架构**及其实现，选手可以参考LLM推理和Classic AIOps的实现并比较他们的优缺点。相比较一个端对端的Agent方案，当前的架构是一个准确性、确定性、效率和扩展性的一个折中，在获取准确的数据以后进行初步的异常召回。在此之后的分析过程中，经典的AIOps方案基于关联分析+规则得到根因推荐列表，其规则明确但泛化性有限。LLM有幻觉风险，但可以通过prompt的设计、multiple-runs和Judge Agents一定程度上提高分析的置信度（后面详细进行介绍）：

```
┌──────────────────────────────────────────────────────┐
│                   问题输入层                           │
│  故障时间、候选根因列表、问题描述                        │
└──────────────────────────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────┐
│                 数据收集层（并行）                       │
│  ┌────────┐  ┌────────┐  ┌────────┐  ┌────────┐    │
│  │ 指标数据│  │ 日志数据│  │ 追踪数据│  │ 实体数据│    │
│  └────────┘  └────────┘  └────────┘  └────────┘    │
└──────────────────────────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────┐
│              异常检测层（多维度）                        │
│  资源异常 + 应用异常 + 日志异常 + 链路异常               │
└──────────────────────────────────────────────────────┘
                         ↓
        ┌────────────────┴────────────────┐
        ↓                                  ↓
┌──────────────────┐            ┌──────────────────┐
│  模式1：ReAct│            │ 模式2：AIOps引擎 │
│  (LLM推理)        │            │  (专家规则)       │
└──────────────────┘            └──────────────────┘
        ↓                                  ↓
        └────────────────┬────────────────┘
                         ↓
┌──────────────────────────────────────────────────────┐
│                  结果输出层                            │
│  根因服务 + 故障类型 + 置信度 + 证据链                  │
└──────────────────────────────────────────────────────┘
```

> **💡 实现细节索引**：
> 
> 本架构的各层实现细节分布在不同章节：
> - **数据收集层**：`src/aiops_engine/parallel_data_coordinator.py` - 并行数据收集机制
> - **异常检测层**：`src/aiops_engine/anomaly_detection.py` - 详见[第三部分：异常检测算法实现及建议](#第三部分异常检测算法实现及建议)
> - **推理分析层**：`src/react_agent.py` - 详见[第四部分：大模型Agent优化建议](#第四部分大模型agent优化建议)
> 
> 下面介绍两种分析模式的核心流程。

#### 2.1.2 模式1：ReAct（LLM推理）

**实现文件**：`src/enhanced_agent.py`

**核心流程**：

```python
# 📁 src/enhanced_agent.py:101-178
async def enhanced_anomaly_based_rca(
    time_range: str,
    candidate_root_causes: List[str],
    problem_id: str = "unknown",
    debug: bool = False,
    offline_mode: bool = False
) -> Any:
    """基于异常检测的智能RCA分析"""
    
    # 步骤1：创建AIOps引擎（用于数据收集和异常检测）
    aiops_engine = AIOpsRCAEngine(
        debug=debug, 
        offline_mode=offline_mode, 
        problem_id=problem_id
    )
    
    # 步骤2：并行数据收集
    data_bundle = await aiops_engine.data_coordinator.collect_comprehensive_data(
        time_range=time_range,
        candidates=candidate_root_causes
    )
    
    # 步骤3：多维度异常检测
    anomalies = aiops_engine.anomaly_detector.detect_all_anomalies(data_bundle)
    
    # 步骤4：使用ReAct进行智能分析
    analysis = await compute_anomaly_based_rca(
        anomalies=anomalies,
        time_range=time_range,
        candidate_root_causes=candidate_root_causes,
        problem_id=problem_id
    )
    
    return analysis
```

**优势**：
- 灵活推理，适应复杂场景
- 自然语言输出，可解释性强
- 可处理未知故障类型

**适用场景**：
- 复杂的多服务故障
- 需要深度推理的场景
- 对可解释性要求高的情况

#### 2.1.3 模式2：Classic AIOps引擎

**实现文件**：`src/aiops_engine/aiops_rca_engine.py`

**核心流程**：

```python
# 📁 src/aiops_engine/aiops_rca_engine.py:59-98
class AIOpsRCAEngine:
    """基于专家规则的根因分析引擎"""
    
    async def analyze_root_cause(self, time_range: str, 
                                candidates: List[str]) -> List[RootCauseScore]:
        """执行完整的根因分析"""
        
        # 1. 并行数据收集
        data_bundle = await self.data_coordinator.collect_comprehensive_data(
            time_range, candidates
        )
        
        # 2. 异常检测分析
        anomalies = self.anomaly_detector.detect_all_anomalies(data_bundle)
        
        # 3. 服务关联分析
        correlations = self.correlation_analyzer.analyze_service_correlations(
            anomalies, data_bundle
        )
        
        # 4. 专家规则评分
        scored_results = self.expert_rules.evaluate_candidates(
            candidates, anomalies, correlations, data_bundle
        )
        
        return scored_results
```

**优势**：
- 快速响应，低延迟
- 确定性输出，稳定可靠
- 无需LLM调用，成本低

**适用场景**：
- 常见故障类型
- 对响应速度要求高的场景
- 离线模式或资源受限环境

---

### 2.2 架构扩展思路

在理解了本教程的实际架构后，选手可以探索以下框架级的扩展方向。这些扩展将改变系统的整体架构模式，影响多个模块的协作方式。

#### 2.2.1 扩展方向1：离线学习闭环

**核心思路**：建立在线推理+离线学习的闭环架构，从历史案例中自动提炼规则

**架构变化**：

```
原架构（单向流程）：
输入 → 数据收集 → 异常检测 → 推理分析 → 输出

新架构（闭环反馈）：
输入 → 数据收集 → 异常检测 → 推理分析 → 输出
                                    ↓
                            历史案例存储
                                    ↓
                            离线学习引擎
                                    ↓
                    规则库更新（闭环反馈）
```


**预期效果**：
- 准确率持续提升
- 规则库持续扩充
- 适应新的故障模式

**参考资料**：

- Binpeng Shi, Yu Luo, Jingya Wang, Yongxin Zhao, Shenglin Zhang, Bowen
Hao, Chenyu Zhao, Yongqian Sun, Zhi Zhang, Ronghua Sun, Haihua Li,
Wei Song, Xiaolong Chen, Jingbo Miao, and Dan Pei. 2025. FlowXpert: Expertizing Troubleshooting Workflow Orchestration with Knowledge Base
and Multi-Agent Coevolution. In Proceedings of the 31st ACM SIGKDD
Conference on Knowledge Discovery and Data Mining V.2 (KDD ’25), August 3–7, 2025, Toronto, ON, Canada. ACM, New York, NY, USA, 12 pages.
https://doi.org/10.1145/3711896.3737221

---

#### 2.2.2 扩展方向2：SOP约束推理

**核心思路**：改变推理流程架构，建立符合运维直觉的分层诊断流程：先判断故障类型（慢 vs 错），再按类型分层定位。下面是一个示意的SOP约束，选手可以在此基础之上进一步对SOP进行扩展，也可以参考其他工作对SOP的生成和基于SOP的workflow以及执行进行扩展。当然，选手可以采用在prompt中内置SOP,或者通过RAG知识库，或者通过agent方式进行SOP约束。

**架构变化**：

```
原架构（并行全局推理）：
并行收集所有数据 → 全局异常检测 → 全局推理

新架构（分层推理）：
                Service层检测
                      ↓
            判断故障类型（慢 vs 错）
                ↙          ↘
        错误故障          慢故障
            ↓                ↓
    调用链分析        Pod层检测
    定位根因服务          ↓
            ↓          是否Pod异常？
        返回根因      ↙          ↘
                  是              否
                  ↓                ↓
              返回根因        Node层检测
                                  ↓
                              返回根因
```


**SOP流程图**：

```
┌─────────────────────────────────────────┐
│  阶段1：Service层检测                     │
│  检测服务的错误率、响应时间等指标          │
└─────────────────────────────────────────┘
                  ↓
┌─────────────────────────────────────────┐
│  判断故障类型                             │
│  错误故障 / 慢故障 / 混合故障             │
└─────────────────────────────────────────┘
          ↙                    ↘
  【错误故障路径】          【慢故障路径】
          ↓                        ↓
┌──────────────────┐    ┌──────────────────┐
│  调用链分析       │    │  阶段2：Pod层检测 │
│  找最上游错误服务  │    │  检测Pod资源异常  │
└──────────────────┘    └──────────────────┘
          ↓                   ↙        ↘
    返回根因服务          Pod异常      Pod正常
                            ↓            ↓
                  ┌──────────────┐  返回Service
                  │ 阶段3：Node检测│  自身问题
                  │ 检测Node资源  │
                  └──────────────┘
                      ↙        ↘
                  Node异常    Node正常
                    ↓            ↓
                返回Node问题  返回Pod问题
```

**预期效果**：
- 减少LLM搜索空间
- 符合运维直觉
- 提升诊断效率

**参考资料**：

- Changhua Pei, Zexin Wang, Fengrui Liu, Zeyan Li, Yang Liu, Xiao He, Rong Kang, Tieying Zhang, Jianjun Chen, Jianhui Li, Gaogang Xie, and Dan Pei. 2025. Flow-of-Action: SOP Enhanced LLM-Based Multi-Agent System for Root Cause Analysis. In Companion Proceedings of the ACM Web Conference 2025 (WWW Companion ’25), April 28-May 2, 2025, Sydney, NSW, Australia. ACM, New York, NY, USA, 10 pages. https://doi.org/10.1145/3701716.3715225

---

#### 2.2.3 扩展方向3：裁判Agent机制

**核心思路**：新增多Agent协作架构，通过并行推理和投票决策降低误判

**架构变化**：

```
原架构（单一推理）：
异常数据 → ReAct → 输出

新架构（多Agent协作）：
异常数据 → ┌─ ReAct ──┐
           ├─ AIOps引擎 ──┤
           └─ SOP流程 ────┘
                  ↓
            结果对比分析
                  ↓
            裁判Agent决策
                  ↓
                输出
```

**预期效果**：
- 降低误判率20-30%
- 提升稳定性
- 解决单一模型幻觉问题

**参考方案**：

- Chen, Yinfang, Manish Shetty, Gagan Somashekar, Minghua Ma, Yogesh Simmhan, Jonathan Mace, Chetan Bansal, Rujia Wang, and Saravan Rajmohan. "Aiopslab: A holistic framework to evaluate ai agents for enabling autonomous clouds." arXiv preprint arXiv:2501.06706 (2025).

- Lianmin Zheng, Wei-Lin Chiang, Ying Sheng, Siyuan
Zhuang, Zhanghao Wu, Yonghao Zhuang, Zi Lin, Zhuohan Li, Dacheng Li, Eric Xing, et al. 2024. Judging llmas-a-judge with mt-bench and chatbot arena. Advances
in Neural Information Processing Systems (NeurIPS’24)
(2024).

---

### 2.3 业界方案参考

在了解了本教程各模块的详细实现后，我们建议选手也参考业界优秀方案(https://www.aiops.cn/aiopschallenge/)进行扩展优化.


---


## 第三部分：异常检测算法实现及建议

> **实现文件**：`src/aiops_engine/anomaly_detection.py`（885行）

### 3.1 项目采用基础的异常检测方法：统计异常检测

#### 核心架构

项目采用**基于统计学方法**进行异常检测，结合多维度指标和专家规则。

```python
# 📁 src/aiops_engine/anomaly_detection.py:79-137
class AnomalyDetectionEngine:
    """A2层：异常检测引擎
    
    基于统计学方法检测各类监控数据中的异常
    """
    
    def __init__(self, debug: bool = False):
        self.debug = debug
        self.logger = logging.getLogger(__name__)
        
        # 异常检测阈值配置
        self.thresholds = {
            # CPU相关阈值
            'cpu_usage': {
                'z_score': 1.5,            # Z分数阈值
                'percentage_change': 100,  # 百分比变化阈值
                'absolute_high': 0.70      # 绝对值阈值
            },
            
            # 内存相关阈值
            'memory_usage': {
                'z_score': 1.5,
                'percentage_change': 100,
                'absolute_high': 0.70
            },
            
            # 网络延迟阈值
            'latency': {
                'z_score': 1.5,
                'percentage_change': 200,
                'absolute_high': 2.0
            },
            
            # 错误率阈值
            'error_rate': {
                'z_score': 2.0,
                'percentage_change': 300,
                'absolute_high': 0.05
            },
            
            # GC时间阈值
            'gc_time': {
                'z_score': 2.5,
                'percentage_change': 200,
                'absolute_high': 1.0
            }
        }
```

#### 异常检测流程

在此基础上，本教程实现了多层次的异常检测：

```python
# 📁 src/aiops_engine/anomaly_detection.py:138-182
def detect_all_anomalies(self, data_bundle) -> List[Anomaly]:
    """检测所有类型的异常"""
    
    anomalies = []
    
    # 1. K8s指标异常检测（资源层）
    k8s_anomalies = self._detect_k8s_metrics_anomalies(
        data_bundle.k8s_metrics, 
        data_bundle.baseline_k8s_metrics,
        data_bundle.start_time
    )
    anomalies.extend(k8s_anomalies)
    
    # 2. APM指标异常检测（应用层）
    apm_anomalies = self._detect_apm_metrics_anomalies(
        data_bundle.apm_metrics,
        data_bundle.baseline_apm_metrics, 
        data_bundle.start_time
    )
    anomalies.extend(apm_anomalies)
    
    # 3. 日志异常检测
    log_anomalies = self._detect_log_anomalies(
        data_bundle.logs,
        data_bundle.baseline_logs,
        data_bundle.start_time
    )
    anomalies.extend(log_anomalies)
    
    # 4. 链路异常检测
    trace_anomalies = self._detect_trace_anomalies(
        data_bundle.traces,
        data_bundle.start_time
    )
    anomalies.extend(trace_anomalies)
    
    # 5. 因果分析：资源问题优先为根因
    causal_analyzed_anomalies = self._perform_causal_analysis(anomalies)
    
    return causal_analyzed_anomalies
```


**关键参数说明**：
- **Z分数（z_score）**：衡量当前值偏离基线均值的标准差倍数
- **百分比变化（percentage_change）**：相对基线的变化幅度
- **阈值配置（threshold_config）**：不同指标的判定标准

### 3.2 服务关联分析

本教程实现了服务间的关联性分析框架，在Classic AIOps思路上，选手可以在此基础上进一步扩展：

```python
# 📁 src/aiops_engine/anomaly_detection.py:820-845
class CorrelationAnalysisEngine:
    """关联分析引擎"""
    
    def __init__(self, debug: bool = False):
        self.debug = debug
        self.logger = logging.getLogger(__name__)
    
    def analyze_service_correlations(self, anomalies: List[Anomaly], 
                                   data_bundle) -> List[ServiceCorrelation]:
        """分析服务间的关联性"""
        
        correlations = []
        
        # 1. 基于异常传播的关联分析
        propagation_correlations = self._analyze_anomaly_propagation(anomalies)
        correlations.extend(propagation_correlations)
        
        # 2. 基于时序数据的关联分析
        metric_correlations = self._analyze_metric_correlations(data_bundle)
        correlations.extend(metric_correlations)
        
        return correlations
```

### 3.3 专家规则引擎

本教程集成了基于运维经验的专家规则初步实现：

```python
# 📁 src/aiops_engine/expert_rules.py:63-115
class ExpertRulesEngine:
    """专家规则引擎
    
    编码运维专家的故障诊断经验和模式识别规则
    """
    
    def __init__(self, debug: bool = False):
        self.debug = debug
        self.logger = logging.getLogger(__name__)
        
        # 初始化专家规则库
        self.rules = self._initialize_expert_rules()
    
    def evaluate_candidates(self, candidates: List[str], 
                          anomalies: List[Anomaly],
                          correlations: List[ServiceCorrelation],
                          data_bundle) -> List[RootCauseScore]:
        """评估候选根因，返回评分结果"""
        
        scored_results = []
        
        for candidate in candidates:
            service, fault_type = self._parse_candidate(candidate)
            
            # 应用专家规则
            matching_rules = self._find_matching_rules(candidate, service, anomalies)
            
            # 计算综合得分
            score = self._calculate_comprehensive_score(
                candidate, service, fault_type,
                anomalies, correlations, matching_rules, data_bundle
            )
            
            scored_results.append(score)
        
        # 按置信度排序
        scored_results.sort(key=lambda x: x.confidence, reverse=True)
        
        return scored_results
```

---

### 3.3 模块级扩展：多算法异常检测融合

本教程当前使用统计方法，选手可以探索多种异常检测算法的融合以提升检测准确率。

#### 核心思路

集成多种异常检测算法，通过投票机制融合结果，降低单一算法的局限性。

#### 实施方案

```python
#  以下为扩展建议，非本教程实现

class MultiAlgorithmDetector:
    """多算法异常检测器"""
    
    def detect_with_ensemble(self, metrics):
        """集成多种算法"""
        
        # 算法1：3σ统计（当前实现）
        sigma_anomalies = self.detect_3sigma(metrics)
        
        # 算法2：LSTM时序预测
        lstm_anomalies = self.detect_lstm(metrics)
        
        # 算法3：Isolation Forest
        forest_anomalies = self.detect_isolation_forest(metrics)
        
        # 投票机制：多数算法认为异常才判定为异常
        final_anomalies = self.vote(
            sigma_anomalies, 
            lstm_anomalies, 
            forest_anomalies
        )
        
        return final_anomalies
    
    def detect_3sigma(self, metrics):
        """3σ统计方法"""
        pass
    
    def detect_lstm(self, metrics):
        """LSTM时序预测"""
        # 训练LSTM模型预测下一时刻的值
        # 实际值与预测值差异过大则判定为异常
        pass
    
    def detect_isolation_forest(self, metrics):
        """Isolation Forest离群点检测"""
        # 使用sklearn的IsolationForest
        # 检测多维度指标中的离群点
        pass
    
    def vote(self, *anomaly_lists):
        """投票机制"""
        # 多数算法认为异常才判定为异常
        # 降低误报率
        pass
```

#### 扩展考虑

1. **异常检测召回和准确率的平衡**：高准确率的异常检测有助于把更精炼的context提供给LLM，高召回的异常检测把尽可能多的context提供给LLM。
2. **执行效率和可扩展性的平衡**: 小模型或者统计模型执行效率高，大模型性对规则阈值的泛化性更强但延迟高且有幻觉风险。
3. **多维度异常的融合与因果分析**：不同维度的异常（指标、日志、链路）需要综合判断，建议建立异常优先级（错误 > 资源 > 性能），并结合物理意义进行判断。

#### 参考资料

- 更多的异常检测方法和Benchmark可以参考：Si, H., Li, J., Pei, C., Cui, H., Yang, J., Sun, Y., Zhang, S., Li, J., Zhang, H., Han, J. and Pei, D., 2024, October. Timeseriesbench: An industrial-grade benchmark for time series anomaly detection models. In 2024 IEEE 35th International Symposium on Software Reliability Engineering (ISSRE) (pp. 61-72). IEEE. https://github.com/dawnvince/EasyTSAD/


---

## 第四部分：大模型Agent优化建议

> **实现文件**：`src/prompts.py`, `src/config.py`, `src/react_agent.py`, `src/agent.py`  
> **核心目标**：理解本教程的Prompt设计、数据获取方式、两种分析模式及其优化方向

---

### 4.1 Agent模式选择

项目当前使用**Hybrid模式**（规则引擎 + LLM分析）进行根因分析。这一节对比不同的Agent模式，帮助选手选择更适合的方案。

#### 4.1.1 当前实现：Hybrid模式

**核心思路**：预处理（异常检测）+ LLM(ReAct模式)分析

```python
# 📁 src/enhanced_agent.py:101-178
async def enhanced_anomaly_based_rca(
    time_range: str,
    candidate_root_causes: List[str],
    problem_id: str = "unknown",
    debug: bool = False,
    offline_mode: bool = False
) -> Any:
    """基于异常检测的智能RCA分析"""
    
    # 步骤1：创建AIOps引擎（用于数据收集和异常检测）
    aiops_engine = AIOpsRCAEngine(
        debug=debug, 
        offline_mode=offline_mode, 
        problem_id=problem_id
    )
    
    # 步骤2：并行数据收集
    data_bundle = await aiops_engine.data_coordinator.collect_comprehensive_data(
        time_range=time_range,
        candidates=candidate_root_causes
    )
    
    # 步骤3：多维度异常检测（规则引擎）
    anomalies = aiops_engine.anomaly_detector.detect_all_anomalies(data_bundle)
    
    # 步骤4：LLM分析
    analysis = await compute_anomaly_based_rca(
        anomalies=anomalies,
        time_range=time_range,
        candidate_root_causes=candidate_root_causes,
        problem_id=problem_id
    )
    
    return analysis
```

**特点**：效率高、有效缓解数据幻象。

**局限**：依赖预处理质量，灵活性有限。

---

#### 4.1.2 可替代的Agent模式

选手可以考虑以下Agent模式作为替代方案：

**模式1：ReAct（Reasoning + Acting）**

核心思想：推理-行动循环，迭代探索。当前模式的进阶版，给Agent更多的数据查询和分析的自主决策空间。

```
输入 → LLM推理（该查什么）→ 查询数据 → 观察结果 → 继续推理 → ... → 输出
```

**适用场景**：需要迭代探索的复杂故障

**优点**：灵活性高，能深入探索

**缺点**：多次LLM调用，成本和延迟较高；需要有效缓解幻觉的机制

**实现建议**：给LLM提供数据查询工具（MCP Tools），让它自主决定查询什么数据。

---

**模式2：Plan-Execute**

核心思想：先制定完整计划，再按计划执行。

```
输入 → LLM制定诊断计划 → 按计划收集数据 → LLM综合分析 → 输出
```

**适用场景**：结构化任务，故障模式已知

**优点**：计划清晰，可解释性强，减少LLM调用

**缺点**：计划可能不准确，灵活性差

**实现建议**：结合SOP，让LLM生成结构化的诊断计划。

---

**模式3：Reflexion（自我反思）**

核心思想：执行 → 评估 → 反思 → 改进。

```
初步诊断 → 验证诊断 → 发现问题 → 反思改进 → 重新诊断
```

**适用场景**：需要高准确率的复杂推理任务

**优点**：自我改进能力，准确率高

**缺点**：多次迭代，成本和延迟高

**实现建议**：初步诊断后，加入验证Agent，如果验证失败则反思并重新诊断。

```python
#  以下为扩展建议，非项目当前实现
async def reflexion_rca(anomalies, time_range, candidates):
    """Reflexion模式：自我反思改进"""
    
    # 第一次诊断
    diagnosis_v1 = await llm_diagnose(anomalies, time_range, candidates)
    
    # 验证诊断
    validation = validate_diagnosis(diagnosis_v1, anomalies)
    
    # 如果验证失败，反思并重新诊断
    if not validation.passed:
        reflection = await llm_reflect(
            diagnosis=diagnosis_v1,
            errors=validation.errors
        )
        diagnosis_v2 = await llm_diagnose(
            anomalies, time_range, candidates, 
            reflection=reflection
        )
        return diagnosis_v2
    
    return diagnosis_v1
```

---

**模式4：Multi-Agent Collaboration**

核心思想：多个专业Agent协作，分工完成任务。

```
输入 → Data Analyst → System Expert → RCA Locator → Validator → 输出
```

**适用场景**：复杂故障诊断，需要多角度分析

**优点**：专业化分工，准确率高，可解释性强

**缺点**：多个LLM调用，成本和延迟较高

**实现建议**：设计4个专业Agent（数据分析师、系统专家、根因定位专家、验证专家），详见4.4.2节。


---

#### 4.1.5 参考资料

- **ReAct**: Yao, Shunyu, Jeffrey Zhao, Dian Yu, Nan Du, Izhak Shafran, Karthik R. Narasimhan, and Yuan Cao. "React: Synergizing reasoning and acting in language models." In The eleventh international conference on learning representations. 2022.
- **Plan-Excute**: Wang, Lei, Wanyu Xu, Yihuai Lan, Zhiqiang Hu, Yunshi Lan, Roy Ka-Wei Lee, and Ee-Peng Lim. "Plan-and-solve prompting: Improving zero-shot chain-of-thought reasoning by large language models." arXiv preprint arXiv:2305.04091 (2023); https://langchain-ai.github.io/langgraph/tutorials/plan-and-execute/plan-and-execute/
- **Reflexion**: Shinn, Noah, Federico Cassano, Ashwin Gopinath, Karthik Narasimhan, and Shunyu Yao. "Reflexion: Language agents with verbal reinforcement learning." Advances in Neural Information Processing Systems 36 (2023): 8634-8652.
- **Multi-Agent**: 详见4.4.2节

---

### 4.2 Prompt设计

#### 4.2.1 Prompt结构

项目使用`create_prompt`函数构建诊断提示词。以下展示改进后的版本：

```python
# 📁 src/prompts.py:36-60（当前版本）
def create_prompt(time_range: str, candidate_root_causes: list[str], format_instructions: str = "") -> str:
    """Create system prompt for failure diagnosis agent."""

    prompt = f"""You are a DevOps Assistant for failure diagnosis.

You will analyze pre-collected telemetry data (metrics, logs, traces) to identify the root cause of system failures.

**Your Analysis Process**:
1. Review the provided anomaly detection results
2. Analyze the evidence from multiple dimensions (metrics, logs, traces)
3. Correlate anomalies with candidate root causes
4. Provide a clear diagnosis with supporting evidence

**Domain Knowledge**:

{tool_parameters}

{agent_rules}

**Failure Scenario**:

An alarm occurred during `{time_range}`.

**Candidate Root Causes**: {candidate_root_causes}

{format_instructions}

"""

    return prompt
```

---

#### 4.2.2 诊断规则

`agent_rules`定义了核心诊断规则：

```python
# 📁 src/prompts.py:10-28
agent_rules = """## CORE DIAGNOSTIC RULES:

**🔄 WORKFLOW**: Preprocess → Anomaly Detection → Fault Identification → Root Cause Localization

** CRITICAL RULES:**
1. **RESOURCE INVESTIGATION FIRST**: If candidates include "service.cpu/.memory/.networkLatency", investigate these BEFORE concluding "service.Failure"
2. **MANDATORY POD DRILLING**: Service symptoms → Find pods → Check pod CPU/memory metrics (k8s.pod domain)
3. **SYMPTOM ≠ ROOT CAUSE**: Connection errors/timeouts = SYMPTOMS. Resource exhaustion = ROOT CAUSE
4. **FORBIDDEN ABSOLUTE METRICS**: NEVER use absolute values. ALWAYS calculate percentage change: ((incident_avg - baseline_avg) / baseline_avg) * 100
5. **RELATIVE THRESHOLDS**: >200% = significant, >500% = severe, >1000% = critical
6. **BASELINE MANDATORY**: Compare incident vs baseline period (strictly no more than 10 minutes before incident)
7. **CPU PATTERN**: CPU "drops" during outages = EFFECT of exhaustion, not evidence against it
8. **INVESTIGATE ALL**: Finding obvious symptoms ≠ skip other candidates
9. **HONEST AT ALL COST**: BE HONEST WITH ALL TOOLS USED AND ANALYSIS RESULTS. DON'T FALSIFY THE RESULTS AND LET ME KNOW IF YOU ARE NOT ABLE TO ACCESS THE DATA OR YOUR ARE NOT SURE ABOUT THE RESULTS.

**📊 EXAMPLES:**
- WRONG: "0.0008 cores is low" → RIGHT: "0.0008 cores = 700% increase from 0.0001 baseline = CRITICAL"
- WRONG: "204MB memory" → RIGHT: "204MB = 23% increase from 166MB baseline = MODERATE"
"""
```

**设计原则**：

1. **资源优先原则**：先检查资源问题（CPU/内存/网络）
2. **相对指标强制**：禁止使用绝对值，必须计算百分比变化
3. **基线对比**：与基线期（故障前10分钟）对比
4. **症状与根因区分**：区分表象（连接错误）和根因（资源耗尽）
5. **Pod级别下钻**：服务异常需下钻到Pod级别检查资源

**规则价值**：
- 避免LLM被表面症状误导
- 强制进行定量分析（百分比变化）
- 确保诊断完整性（检查所有候选根因）

---

### 4.3 配置与工具

#### 4.3.1 性能优化配置

为什么需要性能优化：

LLM应用的主要成本来自Token消耗和响应时间。通过合理配置，可以：
- 减少Token消耗（降低成本）
- 提高响应速度（提升用户体验）
- 避免超出上下文限制

配置项：

项目通过环境变量配置性能优化策略：

```python
# 📁 src/config.py:17-23
PERFORMANCE_CONFIG = {
    "max_context_steps": int(os.getenv("MAX_CONTEXT_STEPS", "5")),  # 限制上下文步数
    "summary_length_limit": int(os.getenv("SUMMARY_LENGTH_LIMIT", "500")),  # 每步摘要长度
    "early_termination_threshold": int(os.getenv("EARLY_TERM_THRESHOLD", "2")),  # 早停阈值
    "enable_context_compression": os.getenv("ENABLE_COMPRESSION", "true").lower() == "true",
    "enable_early_termination": os.getenv("ENABLE_EARLY_TERM", "true").lower() == "true",
}
```

**使用方法**：

```bash
# 调整上下文步数（减少Token消耗）
export MAX_CONTEXT_STEPS=3

# 调整摘要长度（进一步压缩）
export SUMMARY_LENGTH_LIMIT=300

# 启用早停机制（提高效率）
export ENABLE_EARLY_TERM=true
```

**优化建议**：
- 开发阶段：`MAX_CONTEXT_STEPS=5`（保留完整上下文，便于调试）
- 生产环境：`MAX_CONTEXT_STEPS=3`（平衡性能和准确率）
- 成本敏感：启用压缩和早停（`ENABLE_COMPRESSION=true`）

---

#### 4.3.2 调试配置

为什么需要调试配置：

在开发和优化过程中，需要了解：
- Agent的推理过程
- 工具调用的输入输出
- LLM的响应内容
- 错误和异常信息

配置项：

```python
# 📁 src/config.py:26-33
DEBUG_CONFIG = {
    "debug_level": os.getenv("DEBUG_LEVEL", "NONE").upper(),  # NONE, BASIC, DETAILED, FULL
    "max_message_preview": int(os.getenv("DEBUG_MESSAGE_PREVIEW", "300")),
    "debug_to_file": os.getenv("DEBUG_TO_FILE", "false").lower() == "true",
    "debug_file_path": os.getenv("DEBUG_FILE_PATH", "debug_messages.log"),
    "show_tool_results": os.getenv("DEBUG_TOOL_RESULTS", "true").lower() == "true",
    "show_ai_responses": os.getenv("DEBUG_AI_RESPONSES", "true").lower() == "true",
}
```

**使用方法**：

```bash
# 基础调试（显示关键信息）
export DEBUG_LEVEL=BASIC

# 详细调试（显示所有工具调用）
export DEBUG_LEVEL=DETAILED

# 完整调试（保存到文件）
export DEBUG_LEVEL=FULL
export DEBUG_TO_FILE=true
export DEBUG_FILE_PATH=my_debug.log
```

调试级别：
- `NONE`：无调试信息（生产环境）
- `BASIC`：显示关键步骤和错误
- `DETAILED`：显示工具调用和AI响应
- `FULL`：显示所有细节，保存到文件

---

#### 4.3.3 LLM应用可观测

为什么需要可观测：

LLM应用是"黑盒"，基于LLM的RCA应用开发过程中，选手可能难以了解内部运行情况。通过可观测工具，可以：
- 查看各Agent的推理步骤和决策过程
- 监控工具调用的频率和耗时
- 统计Token消耗和成本
- 发现代码执行的性能瓶颈和异常

**可以观测到什么**：

使用阿里云ARMS的LLM应用监控，可以看到：
- **推理链路**：Agent的每一步推理和行动
- **工具调用**：调用了哪些工具、参数是什么、返回了什么
- **Token统计**：每次调用消耗的Token数量
- **性能指标**：响应时间、成功率、错误率
- **异常追踪**：幻觉、工具调用失败等问题

**参考资料**：
- [ARMS LLM应用监控文档](https://help.aliyun.com/zh/arms/application-monitoring/user-guide/use-the-arms-agent-for-python-to-monitor-llm-applications)
- [示例代码](https://github.com/alibabacloud-observability/tianchi-2025/tree/agent_b/aliyun-python-agent)

**实际价值**：

通过可观测，选手可以：
- 发现Agent重复调用相同工具（优化工具调用策略）
- 识别Token消耗过高的步骤（优化Prompt）
- 定位性能瓶颈（优化数据查询）
- 发现幻觉问题（改进Prompt或增加验证）


---

### 4.4 进阶优化方向

以下是可供探索的优化方向，供选手参考：

#### 4.4.1 动态Few-Shot选择

**核心思想**：根据候选根因动态选择相关的历史案例作为Few-Shot示例。

```python
#  以下为优化建议，非本教程当前实现
def select_relevant_examples(candidate_root_causes, example_pool):
    """根据候选根因动态选择相关示例"""
    relevant_examples = []
    
    for candidate in candidate_root_causes:
        service, fault_type = candidate.split('.')
        
        # 查找相似的历史案例
        for example in example_pool:
            if example['fault_type'] == fault_type:
                relevant_examples.append(example)
                break
    
    return relevant_examples[:3]  # 最多3个示例
```

**应用示例**：
- 候选根因包含CPU故障时，提供CPU故障的诊断示例
- 候选根因包含网络故障时，提供网络故障的诊断示例


**实现要点**：
1. 收集历史诊断案例（正确的根因分析）
2. 按故障类型分类（CPU/内存/网络/应用）
3. 在Prompt构建时动态插入相关案例

参考资料：
Shan, Alexander, Jasleen Kaur, Rahul Singh, Tarun Banka, Raj Yavatkar, and T. Sridhar. "Rca copilot: Transforming network data into actionable insights via large language models." In ICC 2025-IEEE International Conference on Communications, pp. 1566-1571. IEEE, 2025.

---

#### 4.4.2 多角色Agent协作（Multi-Agent Collaboration）

**核心思想**：将根因分析任务分解为多个专业角色，每个角色有专门的Prompt和职责，通过协作完成诊断（参考：[Multi-Agent RCA Framework](https://arxiv.org/pdf/2506.10043)）。

**角色设计**：

```python
#  以下为优化建议，非本教程当前实现
class MultiAgentRCASystem:
    """多角色Agent根因分析系统"""
    
    def __init__(self):
        # 角色1：数据分析师（Data Analyst）
        self.data_analyst = Agent(
            role="Data Analyst",
            prompt=self._create_data_analyst_prompt()
        )
        
        # 角色2：系统专家（System Expert）
        self.system_expert = Agent(
            role="System Expert",
            prompt=self._create_system_expert_prompt()
        )
        
        # 角色3：根因定位专家（Root Cause Locator）
        self.rca_locator = Agent(
            role="Root Cause Locator",
            prompt=self._create_rca_locator_prompt()
        )
        
        # 角色4：验证专家（Validator）
        self.validator = Agent(
            role="Validator",
            prompt=self._create_validator_prompt()
        )
    
    async def diagnose(self, anomalies, time_range, candidates):
        """多角色协作诊断流程"""
        
        # 阶段1：数据分析师 - 分析异常模式
        data_analysis = await self.data_analyst.analyze(
            task="分析异常数据，识别关键指标变化和异常模式",
            data=anomalies
        )
        
        # 阶段2：系统专家 - 提供领域知识
        system_insights = await self.system_expert.analyze(
            task="基于系统架构和领域知识，解释异常可能的原因",
            data_analysis=data_analysis,
            candidates=candidates
        )
        
        # 阶段3：根因定位专家 - 定位根因
        root_causes = await self.rca_locator.analyze(
            task="综合数据分析和系统知识，定位最可能的根因",
            data_analysis=data_analysis,
            system_insights=system_insights,
            candidates=candidates
        )
        
        # 阶段4：验证专家 - 验证结论
        final_result = await self.validator.analyze(
            task="验证根因定位的合理性，检查证据链完整性",
            root_causes=root_causes,
            data_analysis=data_analysis
        )
        
        return final_result
```

**角色Prompt设计**：

**1. 数据分析师（Data Analyst）**

```python
def _create_data_analyst_prompt(self):
    """数据分析师Prompt：专注于数据模式识别"""
    return """You are a Data Analyst specializing in observability data analysis.

**Your Responsibilities**:
1. Analyze anomaly detection results (metrics, logs, traces)
2. Identify key metric changes and patterns
3. Calculate statistical significance (percentage changes, z-scores)
4. Summarize anomaly characteristics

**Analysis Guidelines**:
- Focus on RELATIVE changes, not absolute values
- Compare incident period vs baseline period
- Identify correlations between different anomalies
- Highlight the most significant anomalies (>200% change)

**Output Format**:
- Key anomalies: List of significant anomalies with metrics
- Patterns: Identified patterns (e.g., cascading failures, resource exhaustion)
- Severity: Rank anomalies by severity
- Correlations: Related anomalies across dimensions
"""

**2. 系统专家（System Expert）**

```python
def _create_system_expert_prompt(self):
    """系统专家Prompt：提供领域知识和架构理解"""
    return """You are a System Expert with deep knowledge of microservice architectures and Kubernetes.

**Your Responsibilities**:
1. Interpret data analysis results in the context of system architecture
2. Explain potential causes based on domain knowledge
3. Identify service dependencies and impact chains
4. Distinguish between symptoms and root causes

**Domain Knowledge**:
- Microservice call chains and dependencies
- Kubernetes resource management (CPU, memory, network)
- Common failure patterns (OOM, CPU throttling, network latency)
- Service-to-Pod-to-Node hierarchy

**Analysis Guidelines**:
- Resource exhaustion (CPU/memory) is often ROOT CAUSE
- Connection errors/timeouts are often SYMPTOMS
- Check Pod-level resources when service shows issues
- Consider cascading failures in service dependencies

**Output Format**:
- Potential causes: List of possible root causes with explanations
- Impact analysis: How anomalies propagate through the system
- Symptom vs root cause: Clear distinction
- Recommendations: What to investigate further
"""

**3. 根因定位专家（Root Cause Locator）**

```python
def _create_rca_locator_prompt(self):
    """根因定位专家Prompt：综合信息定位根因"""
    return """You are a Root Cause Locator specializing in failure diagnosis.

**Your Responsibilities**:
1. Synthesize data analysis and system expert insights
2. Evaluate each candidate root cause against evidence
3. Select the most likely root cause(s) with confidence scores
4. Build evidence chain to support the conclusion

**Evaluation Criteria**:
1. Evidence strength: Strong anomalies (>500% change) vs weak signals
2. Temporal correlation: Anomaly timing matches failure time
3. Causal relationship: Root cause → symptoms (not reverse)
4. Completeness: Explains all major anomalies

**Decision Process**:
1. For each candidate, score based on evidence
2. Prioritize resource-level root causes (CPU/memory/network)
3. Verify causal direction (not just correlation)
4. Select top 1-3 root causes with confidence scores

**Output Format**:
- Root causes: Ranked list (1-3) with confidence scores
- Evidence chain: Supporting evidence for each root cause
- Reasoning: Step-by-step explanation
- Alternative hypotheses: Other possible causes (if any)
"""

**4. 验证专家（Validator）**

```python
def _create_validator_prompt(self):
    """验证专家Prompt：验证结论合理性"""
    return """You are a Validator ensuring the quality and correctness of root cause analysis.

**Your Responsibilities**:
1. Verify the logic and evidence chain
2. Check for common pitfalls and biases
3. Ensure all candidate root causes were considered
4. Validate confidence scores are reasonable

**Validation Checklist**:
- Evidence chain is complete and logical
- Root cause explains all major anomalies
- Temporal correlation is correct
- Symptom vs root cause distinction is clear
- All candidates were evaluated fairly
- Confidence scores match evidence strength

**Common Pitfalls to Check**:
-  Confusing symptoms with root causes
-  Using absolute values instead of relative changes
-  Ignoring baseline comparison
-  Overlooking resource-level issues
-  Jumping to conclusions without evidence

**Output Format**:
- Validation result: PASS / FAIL / NEEDS_REVISION
- Issues found: List of problems (if any)
- Final diagnosis: Confirmed root cause(s) with evidence
- Confidence: Overall confidence score (0-1)
"""
```

**协作流程图**：

```
┌─────────────────┐
│  Anomaly Data   │
└────────┬────────┘
         │
         ▼
┌─────────────────────────────────────────┐
│  角色1: Data Analyst                    │
│  - 分析异常模式                         │
│  - 计算统计显著性                       │
│  - 识别关键异常                         │
└────────┬────────────────────────────────┘
         │ data_analysis
         ▼
┌─────────────────────────────────────────┐
│  角色2: System Expert                   │
│  - 提供领域知识                         │
│  - 解释潜在原因                         │
│  - 区分症状和根因                       │
└────────┬────────────────────────────────┘
         │ system_insights
         ▼
┌─────────────────────────────────────────┐
│  角色3: Root Cause Locator              │
│  - 综合分析结果                         │
│  - 评估候选根因                         │
│  - 定位最可能的根因                     │
└────────┬────────────────────────────────┘
         │ root_causes
         ▼
┌─────────────────────────────────────────┐
│  角色4: Validator                       │
│  - 验证逻辑和证据链                     │
│  - 检查常见陷阱                         │
│  - 确认最终诊断                         │
└────────┬────────────────────────────────┘
         │
         ▼
┌─────────────────┐
│  Final Result   │
└─────────────────┘
```

**优势**：
- **专业化分工**：每个角色专注于特定任务，提升质量
- **多重验证**：多个角色交叉验证，减少错误
- **可解释性强**：每个阶段的推理过程清晰
- **灵活扩展**：可根据需求增加或调整角色

**劣势**：
-  **成本增加**：需要多次LLM调用（2-3倍）
-  **延迟增加**：顺序执行导致延迟增加
-  **复杂度高**：需要设计角色交互和信息传递

**实现要点**：
1. **角色Prompt设计**：每个角色有明确的职责和输出格式
2. **信息传递**：设计清晰的数据结构在角色间传递
3. **并行优化**：部分角色可并行执行（如Data Analyst + System Expert）
4. **失败处理**：某个角色失败时的降级策略
5. **成本控制**：简单问题可跳过某些角色（如Validator）


**参考文献**：
- Sun, Yongqian, Yu Luo, Xidao Wen, Yuan Yuan, Xiaohui Nie, Shenglin Zhang, Tong Liu, and Xi Luo. "TrioXpert: An automated incident management framework for microservice system." arXiv preprint arXiv:2506.10043 (2025).


---

#### 4.4.3 多模型集成（基于Qwen系列）

**核心思想**：使用Qwen系列的不同规模模型进行诊断，通过加权融合得出最终结果，平衡准确率、成本和延迟。当然你也可以选定特定模型，然后通过多次请求该模型，然后进行voting。

```python
#  以下为优化建议，非本教程当前实现
async def qwen_ensemble_diagnosis(anomalies, time_range, candidates):
    """基于Qwen系列的多模型集成诊断"""
    
    # 使用Qwen系列不同规模的模型进行诊断
    results = []
    
    # 模型1：Qwen-Max（最大模型，准确率最高但延迟较高）
    result1 = await diagnose_with_model("qwen-max", anomalies, time_range, candidates)
    results.append({
        "model": "qwen-max", 
        "weight": 0.5,  # 最高权重
        "result": result1,
        "reasoning_depth": "deep"  # 深度推理
    })
    
    # 模型2：Qwen-Plus（中等模型，平衡准确率和速度）
    result2 = await diagnose_with_model("qwen-plus", anomalies, time_range, candidates)
    results.append({
        "model": "qwen-plus", 
        "weight": 0.3,  # 中等权重
        "result": result2,
        "reasoning_depth": "medium"  # 中等推理
    })
    
    # 模型3：Qwen-Turbo（快速模型，延迟低但准确率略低）
    result3 = await diagnose_with_model("qwen-turbo", anomalies, time_range, candidates)
    results.append({
        "model": "qwen-turbo", 
        "weight": 0.2,  # 较低权重
        "result": result3,
        "reasoning_depth": "fast"  # 快速推理
    })
    
    # 加权融合
    final_result = weighted_vote(results)
    
    # 记录集成诊断详情
    final_result["ensemble_details"] = {
        "models_used": ["qwen-max", "qwen-plus", "qwen-turbo"],
        "individual_results": results,
        "confidence_boost": calculate_confidence_boost(results)
    }
    
    return final_result

def weighted_vote(results):
    """加权投票机制"""
    root_cause_votes = {}
    
    for result in results:
        model_weight = result["weight"]
        root_causes = result["result"].get("root_causes", [])
        
        for rc in root_causes:
            if rc not in root_cause_votes:
                root_cause_votes[rc] = 0
            root_cause_votes[rc] += model_weight
    
    # 选择得票最高的根因
    sorted_causes = sorted(root_cause_votes.items(), key=lambda x: x[1], reverse=True)
    
    return {
        "root_causes": [cause for cause, _ in sorted_causes[:2]],  # 前2个
        "confidence": sorted_causes[0][1] if sorted_causes else 0,
        "voting_details": root_cause_votes
    }
```

**预期收益**：
- 准确率提升8-12%（相比单一模型）
- 鲁棒性增强（单模型错误可被其他模型纠正）
- 成本可控（使用国产Qwen系列，成本比GPT-4低60-80%）
-  延迟增加（但通过异步并行可控制在最慢模型的延迟内）

**权重调整策略**：

```python
#  以下为优化建议，非本教程当前实现
def adjust_weights_by_complexity(candidates, anomalies):
    """根据问题复杂度动态调整权重"""
    
    complexity = calculate_complexity(candidates, anomalies)
    
    if complexity == "simple":
        # 简单问题：提高Turbo权重，降低成本
        return {"qwen-max": 0.3, "qwen-plus": 0.3, "qwen-turbo": 0.4}
    elif complexity == "medium":
        # 中等问题：平衡权重
        return {"qwen-max": 0.4, "qwen-plus": 0.4, "qwen-turbo": 0.2}
    else:
        # 复杂问题：提高Max权重，确保准确率
        return {"qwen-max": 0.6, "qwen-plus": 0.3, "qwen-turbo": 0.1}
```


---

#### 4.4.4 实时数据查询支持

**核心思想**：允许LLM在分析过程中按需查询数据（类似Prompt中提到的"MCP tools"，https://github.com/aliyun/alibabacloud-observability-mcp-server）。

```python
#  以下为优化建议，非本教程当前实现
@tool
def query_metric_on_demand(service: str, metric_type: str, time_range: str) -> Dict:
    """按需查询指标数据"""
    # 调用UModel API
    result = umodel_get_golden_metrics.invoke({
        "domain": "apm",
        "entity_set_name": "apm.service",
        "entity_ids": [service],
        "from_time": parse_time(time_range)[0],
        "to_time": parse_time(time_range)[1]
    })
    return result.data
```

**优势**：
- 灵活性高：LLM可根据中间结果决定查询什么数据
- 适合复杂故障：可深入探索异常细节

**局限性**：
-  Token消耗大幅增加（2-3倍）
-  延迟增加（每次查询需要网络请求）
-  可能导致过度查询

**实现建议**：
1. 限制查询次数（如最多5次）
2. 缓存查询结果避免重复
3. 只在特定场景中启用


---

## 参考资源

**本教程文档**：
- 第一部分：UModel数据获取深度解析
- 第二部分：根因分析方案架构详解
- 第三部分：异常检测算法实现及建议
- 第四部分：大模型Agent优化建议

**官方文档**：
- [阿里云UModel文档](https://help.aliyun.com/zh/cms/cloudmonitor-2-0/user-guide/umodel/)
- [天池比赛页面](https://tianchi.aliyun.com/)
- [基础教程GitHub](https://github.com/alibabacloud-observability/tianchi-2025)
- [LLM应用可观测](https://help.aliyun.com/zh/arms/application-monitoring/user-guide/use-the-arms-agent-for-python-to-monitor-llm-applications)
- [可观测MCP工具](https://github.com/aliyun/alibabacloud-observability-mcp-server)

**技术参考**：
- [LangChain Prompt Engineering](https://python.langchain.com/docs/modules/model_io/prompts/)
- [OpenAI Best Practices](https://platform.openai.com/docs/guides/prompt-engineering)
- [ReAct: Synergizing Reasoning and Acting in Language Models](https://arxiv.org/abs/2210.03629)

---

**通过本部分的学习，您应该能够**：
- 理解本教程的数据获取架构（阿里云SDK）
- 优化Prompt设计提升诊断准确率
- 根据比赛需求调整性能配置
- 探索扩展方向进一步提升成绩

祝各位选手在AIOps比赛中取得优异成绩！

