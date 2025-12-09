/**
 * 简化版树结构编辑器
 * 用于查看和编辑树结构
 */

// 全局变量
let cy; // Cytoscape 实例
let treeData; // 保存原始树数据
let isEditing = false; // 是否处于编辑模式

// 当DOM加载完成时初始化
document.addEventListener('DOMContentLoaded', function() {
    // 初始化树编辑器
    initTreeEditor();
});

// 初始化树编辑器
function initTreeEditor() {
    console.log('初始化树编辑器');
    
    // 获取DOM元素
    const treeContainer = document.getElementById('tree-editor');
    const zoomInBtn = document.getElementById('zoom-in');
    const zoomOutBtn = document.getElementById('zoom-out');
    const zoomResetBtn = document.getElementById('zoom-reset');
    const layoutVerticalBtn = document.getElementById('layout-vertical');
    const layoutHorizontalBtn = document.getElementById('layout-horizontal');
    const layoutRadialBtn = document.getElementById('layout-radial');
    const saveTreeBtn = document.getElementById('save-tree-btn');
    const resetTreeBtn = document.getElementById('reset-tree-btn');

    // 创建Cytoscape实例
    try {
        console.log('尝试创建Cytoscape实例');
        cy = cytoscape({
            container: treeContainer,
            style: [
                {
                    selector: 'node',
                    style: {
                        'label': 'data(label)',
                        'text-valign': 'center',
                        'text-halign': 'center',
                        'color': '#ffffff',
                        'text-outline-width': 1,
                        'text-outline-color': '#333',
                        'background-color': '#2ecc71',
                        'shape': 'roundrectangle',
                        'width': 'label',
                        'height': 'label',
                        'padding': '10px',
                        'font-size': '12px'
                    }
                },
                {
                    selector: 'node[type="contact_request"]',
                    style: {
                        'background-color': '#e74c3c'
                    }
                },
                {
                    selector: 'node:selected',
                    style: {
                        'border-width': '3px',
                        'border-color': '#f1c40f'
                    }
                },
                {
                    selector: 'edge',
                    style: {
                        'width': 2,
                        'line-color': '#95a5a6',
                        'target-arrow-color': '#95a5a6',
                        'target-arrow-shape': 'triangle',
                        'curve-style': 'bezier'
                    }
                },
                {
                    selector: 'edge.new',
                    style: {
                        'line-color': '#27ae60',
                        'target-arrow-color': '#27ae60',
                        'line-style': 'dashed'
                    }
                },
                {
                    selector: 'edge.to-remove',
                    style: {
                        'line-color': '#e74c3c',
                        'target-arrow-color': '#e74c3c',
                        'line-style': 'dashed'
                    }
                }
            ],
            layout: {
                name: 'grid' // 默认使用grid布局作为备选
            },
            minZoom: 0.2,
            maxZoom: 3
        });
        
        console.log('Cytoscape实例创建成功');

        // 在Cytoscape实例创建成功后显示加载状态
        if (treeContainer) {
            const loadingDiv = document.createElement('div');
            loadingDiv.className = 'tree-loading';
            loadingDiv.style.cssText = 'position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%); text-align: center; z-index: 1000; background-color: rgba(255, 255, 255, 0.9); padding: 20px; border-radius: 8px; box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);';
            loadingDiv.innerHTML = `
                <i class="fas fa-spinner fa-spin fa-2x"></i>
                <p style="margin-top: 10px;">正在加载树数据...</p>
            `;
            treeContainer.appendChild(loadingDiv);
        }
    } catch (error) {
        console.error('创建Cytoscape实例失败:', error);
        if (treeContainer) {
            treeContainer.innerHTML = `
                <div class="tree-error">
                    <i class="fas fa-exclamation-triangle"></i> 
                    初始化图形库失败: ${error.message}
                </div>
            `;
        }
        return;
    }
    
    // 加载树数据
    loadTreeData();
    
    // 设置交互和工具栏
    setupTreeInteractions();

    // 缩放控制
    if (zoomInBtn) {
        zoomInBtn.addEventListener('click', () => {
            cy.zoom(cy.zoom() * 1.2);
            cy.center();
        });
    }
    
    if (zoomOutBtn) {
        zoomOutBtn.addEventListener('click', () => {
            cy.zoom(cy.zoom() / 1.2);
            cy.center();
        });
    }
    
    if (zoomResetBtn) {
        zoomResetBtn.addEventListener('click', () => {
            cy.fit();
        });
    }
    
    // 布局控制
    if (layoutVerticalBtn) {
        layoutVerticalBtn.addEventListener('click', () => {
            applyLayout('vertical');
            setActiveLayoutButton(layoutVerticalBtn);
        });
    }
    
    if (layoutHorizontalBtn) {
        layoutHorizontalBtn.addEventListener('click', () => {
            applyLayout('horizontal');
            setActiveLayoutButton(layoutHorizontalBtn);
        });
    }
    
    if (layoutRadialBtn) {
        layoutRadialBtn.addEventListener('click', () => {
            applyLayout('radial');
            setActiveLayoutButton(layoutRadialBtn);
        });
    }
    
    // 保存和重置按钮
    if (saveTreeBtn) {
        saveTreeBtn.addEventListener('click', saveTreeChanges);
    }
    
    if (resetTreeBtn) {
        resetTreeBtn.addEventListener('click', () => {
            if (confirm('确定要重置所有未保存的更改吗？')) {
                loadTreeData();
            }
        });
    }
}

// 加载树数据
async function loadTreeData() {
    console.log('开始加载树数据');
    try {
        // 获取树数据
        const response = await fetch('/api/admin/tree');
        
        if (!response.ok) {
            throw new Error(`HTTP错误: ${response.status}`);
        }
        
        const data = await response.json();
        console.log('接收到树数据:', data);
        
        if (!data.success) {
            throw new Error(data.error || '获取树数据失败');
        }
        
        // 验证数据结构
        if (!data.tree || typeof data.tree !== 'object') {
            throw new Error('树数据格式不正确');
        }
        
        // 保存原始数据
        treeData = data.tree;
        
        // 渲染树
        renderTree();
        
        // 移除加载状态提示
        const loadingDiv = document.querySelector('.tree-loading');
        if (loadingDiv) {
            loadingDiv.remove();
        }
        
        // 启用编辑按钮
        document.getElementById('save-tree-btn').style.display = 'inline-block';
        document.getElementById('reset-tree-btn').style.display = 'inline-block';
        
    } catch (error) {
        console.error('加载树数据失败:', error);
        // 移除加载状态提示
        const loadingDiv = document.querySelector('.tree-loading');
        if (loadingDiv) {
            loadingDiv.remove();
        }
        
        const treeContainer = document.getElementById('tree-editor');
        if (treeContainer) {
            const errorDiv = document.createElement('div');
            errorDiv.className = 'tree-error';
            errorDiv.style.cssText = 'position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%); text-align: center; z-index: 1000; background-color: rgba(255, 255, 255, 0.9); padding: 20px; border-radius: 8px; box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1); color: #e74c3c;';
            errorDiv.innerHTML = `
                <i class="fas fa-exclamation-triangle fa-2x"></i>
                <p style="margin-top: 10px;">加载树数据失败: ${error.message}</p>
            `;
            treeContainer.appendChild(errorDiv);
        }
    }
}

// 渲染树结构
function renderTree() {
    console.log('开始渲染树结构');
    try {
        // 清除现有数据
        cy.elements().remove();
        
        // 验证节点数据
        if (!Array.isArray(treeData.nodes)) {
            console.warn('节点数据不是数组，使用空数组代替');
            treeData.nodes = [];
        }
        
        // 验证边数据
        if (!Array.isArray(treeData.edges)) {
            console.warn('边数据不是数组，使用空数组代替');
            treeData.edges = [];
        }
        
        console.log(`添加${treeData.nodes.length}个节点和${treeData.edges.length}条边`);
        
        // 添加节点
        const nodes = [];
        for (const node of treeData.nodes) {
            if (!node || typeof node !== 'object' || !node.node_id) {
                console.warn('跳过无效节点:', node);
                continue;
            }
            
            nodes.push({
                data: {
                    id: `n${node.node_id}`,
                    label: `${node.node_id}: ${node.name || '未命名'}`,
                    nodeId: node.node_id,
                    name: node.name || '未命名',
                    type: node.node_type || 'ordinary'
                }
            });
        }
        
        // 添加边
        const edges = [];
        for (const edge of treeData.edges) {
            if (!edge || typeof edge !== 'object' || 
                !edge.parent_node_id || !edge.child_node_id) {
                console.warn('跳过无效边:', edge);
                continue;
            }
            
            // 确保源节点和目标节点存在
            const sourceExists = treeData.nodes.some(n => n.node_id === edge.parent_node_id);
            const targetExists = treeData.nodes.some(n => n.node_id === edge.child_node_id);
            
            if (!sourceExists || !targetExists) {
                console.warn(`跳过边 ${edge.parent_node_id}->${edge.child_node_id}，节点不存在`);
                continue;
            }
            
            edges.push({
                data: {
                    id: `e${edge.parent_node_id}-${edge.child_node_id}`,
                    source: `n${edge.parent_node_id}`,
                    target: `n${edge.child_node_id}`
                }
            });
        }
        
        // 将节点和边添加到图中
        if (nodes.length > 0) {
            cy.add(nodes);
            console.log(`成功添加${nodes.length}个节点`);
        } else {
            console.warn('没有有效的节点数据');
        }
        
        if (edges.length > 0) {
            cy.add(edges);
            console.log(`成功添加${edges.length}条边`);
        } else {
            console.warn('没有有效的边数据');
        }
        
        // 应用布局
        applyLayout('vertical');
        
    } catch (error) {
        console.error('渲染树结构失败:', error);
        // 移除加载状态提示
        const loadingDiv = document.querySelector('.tree-loading');
        if (loadingDiv) {
            loadingDiv.remove();
        }
        
        const treeContainer = document.getElementById('tree-editor');
        if (treeContainer) {
            const errorDiv = document.createElement('div');
            errorDiv.className = 'tree-error';
            errorDiv.style.cssText = 'position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%); text-align: center; z-index: 1000; background-color: rgba(255, 255, 255, 0.9); padding: 20px; border-radius: 8px; box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1); color: #e74c3c;';
            errorDiv.innerHTML = `
                <i class="fas fa-exclamation-triangle fa-2x"></i>
                <p style="margin-top: 10px;">渲染树结构失败: ${error.message}</p>
            `;
            treeContainer.appendChild(errorDiv);
        }
    }
}

// 设置树交互
function setupTreeInteractions() {
    // 源节点引用
    let sourceNode = null;
    
    // 节点点击事件
    cy.on('tap', 'node', function(evt) {
        const node = evt.target;
        console.log('点击节点:', node.id(), node.data('name'));
        
        // 如果没有选择源节点，选择当前节点作为源
        if (!sourceNode) {
            sourceNode = node;
            node.select();
            console.log('选择源节点:', node.id());
            return;
        }
        
        // 如果点击的是同一个节点，取消选择
        if (sourceNode.id() === node.id()) {
            sourceNode.unselect();
            sourceNode = null;
            console.log('取消选择源节点');
            return;
        }
        
        // 如果已经有源节点，则创建或删除边
        const targetNode = node;
        
        // 获取节点的真实ID（不带'n'前缀）
        const sourceId = sourceNode.data('nodeId');
        const targetId = targetNode.data('nodeId');
        
        // 检查边是否已存在
        const edgeId = `e${sourceId}-${targetId}`;
        const existingEdge = cy.getElementById(edgeId);
        
        if (existingEdge.length > 0) {
            // 标记要删除的边
            existingEdge.addClass('to-remove');
            console.log(`标记删除边: ${sourceId} -> ${targetId}`);
        } else {
            // 创建新边
            const newEdge = cy.add({
                group: 'edges',
                data: {
                    id: edgeId,
                    source: sourceNode.id(),
                    target: targetNode.id()
                }
            });
            newEdge.addClass('new');
            console.log(`添加新边: ${sourceId} -> ${targetId}`);
        }
        
        // 重置源节点选择
        sourceNode.unselect();
        sourceNode = null;
    });
    
    // 点击空白处取消选择
    cy.on('tap', function(evt) {
        if (evt.target === cy && sourceNode) {
            sourceNode.unselect();
            sourceNode = null;
            console.log('取消选择源节点（点击空白处）');
        }
    });
}

// 设置活动布局按钮
function setActiveLayoutButton(activeButton) {
    document.querySelectorAll('.layout-controls button').forEach(btn => {
        btn.classList.remove('active');
    });
    if (activeButton) {
        activeButton.classList.add('active');
    }
}

// 应用布局
function applyLayout(type) {
    // 将布局类型翻译为中文
    let layoutTypeNameZh = '';
    if (type === 'vertical') {
        layoutTypeNameZh = '垂直';
    } else if (type === 'horizontal') {
        layoutTypeNameZh = '水平';
    } else if (type === 'radial') {
        layoutTypeNameZh = '环形';
    } else {
        layoutTypeNameZh = type;
    }
    console.log(`应用布局: ${layoutTypeNameZh}`);
    
    // 如果没有节点，不应用布局
    if (!cy || cy.nodes().length === 0) {
        console.warn('没有节点，不应用布局');
        return;
    }

    // 默认使用grid布局
    let layoutName = 'grid';
    let layoutOptions = {
        padding: 50,
        animate: false,
        fit: true
    };

    // 根据类型选择布局
    if (type === 'vertical' && typeof dagre !== 'undefined') {
        layoutName = 'dagre';
        layoutOptions.rankDir = 'TB';
    } else if (type === 'horizontal' && typeof dagre !== 'undefined') {
        layoutName = 'dagre';
        layoutOptions.rankDir = 'LR';
    } else if (type === 'radial') {
        layoutName = 'circle';
    }

    // 布局实现名称翻译
    let layoutNameZh = '';
    if (layoutName === 'dagre') {
        layoutNameZh = '有向图布局';
    } else if (layoutName === 'circle') {
        layoutNameZh = '环形布局';
    } else if (layoutName === 'grid') {
        layoutNameZh = '网格布局';
    } else {
        layoutNameZh = layoutName;
    }

    console.log(`使用${layoutNameZh}布局`);

    // 尝试应用布局
    try {
        cy.layout({
            name: layoutName,
            ...layoutOptions
        }).run();
    } catch (error) {
        console.error('应用布局失败，尝试备选布局:', error);
        
        // 如果首选布局失败，尝试使用基本的grid布局
        try {
            cy.layout({
                name: 'grid',
                fit: true
            }).run();
        } catch (e) {
            console.error('备选布局也失败了:', e);
            // 至少确保所有元素可见
            cy.fit();
        }
    }
}

// 保存树结构更改
async function saveTreeChanges() {
    const saveBtn = document.getElementById('save-tree-btn');
    if (!saveBtn) return;
    
    try {
        // 禁用按钮显示加载状态
        saveBtn.disabled = true;
        saveBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> 保存中...';
        
        // 收集所有边
        const edges = [];
        
        // 收集所有非待删除的边
        cy.edges().forEach(edge => {
            if (!edge.hasClass('to-remove')) {
                // 获取源节点和目标节点的ID
                const sourceId = parseInt(edge.source().id().replace('n', ''));
                const targetId = parseInt(edge.target().id().replace('n', ''));
                
                // 验证ID是有效的数字
                if (!isNaN(sourceId) && !isNaN(targetId)) {
                    edges.push({
                        parent_node_id: sourceId,
                        child_node_id: targetId
                    });
                } else {
                    console.warn(`忽略无效的边: ${edge.id()}`);
                }
            }
        });
        
        console.log(`准备保存 ${edges.length} 条边`);
        
        // 发送数据到服务器
        const response = await fetch('/api/admin/tree', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                edges: edges
            })
        });
        
        if (!response.ok) {
            const errorText = await response.text();
            throw new Error(`API错误 (${response.status}): ${errorText}`);
        }
        
        const result = await response.json();
        
        if (!result.success) {
            throw new Error(result.error || '保存失败');
        }
        
        // 重新加载树数据
        console.log(`保存成功! 添加了 ${result.added} 条边，删除了 ${result.removed} 条边`);
        await loadTreeData();
        
        // 显示成功提示 - 翻译为中文
        alert(`树结构保存成功！\n添加了 ${result.added} 条边\n删除了 ${result.removed} 条边`);
    } catch (error) {
        console.error('保存树结构失败:', error);
        alert(`保存失败: ${error.message}`);
    } finally {
        // 恢复按钮状态
        saveBtn.disabled = false;
        saveBtn.innerHTML = '<i class="fas fa-save"></i> 保存修改';
    }
} 