/**
 * 节点管理主入口文件
 * 整合节点管理和规则管理功能
 */

import { setupConfirmModalEvents } from './modal.js';
import { 
    loadNodes, 
    searchNodes, 
    openAddNodeModal, 
    setupNodeModalEvents,
    setNodeSelectCallback,
    getAllNodes,
    getCurrentSelectedNodeId,
    deleteNode
} from './node-management.js';
import { 
    selectNode, 
    clearRulesDisplay, 
    openAddRuleModal, 
    setupRuleModalEvents,
    setCurrentSelectedNodeId as setRuleCurrentNodeId
} from './rule-management.js';
import { 
    selectNodeForExampleAnswer, 
    clearExampleAnswersDisplay,
    setCurrentSelectedNodeIdForExampleAnswer
} from './example-answer-management.js';
import { 
    initAudioManagement,
    generateAudio,
    closeAudioManagement
} from './audio-management.js';
import {
    initNodeNameAudioManagement,
    openNodeNameAudioManagement
} from './node-name-audio-management.js';

// DOM 元素
const addNodeBtn = document.getElementById('add-node-btn');
const nodeSearchInput = document.getElementById('node-search');
const searchBtn = document.getElementById('search-btn');
const addRuleBtn = document.getElementById('add-rule-btn');

// DOM 加载完成后执行
document.addEventListener('DOMContentLoaded', function() {
    // 设置模态框事件
    setupNodeModalEvents();
    setupConfirmModalEvents();
    setupRuleModalEvents();
    
    // 设置节点选择回调，当节点被选中时加载规则和示例答案
    setNodeSelectCallback((nodeId) => {
        if (nodeId === null) {
            clearRulesDisplay();
            clearExampleAnswersDisplay();
            return;
        }
        
        // 从节点列表中找到节点信息
        const allNodes = getAllNodes();
        const node = allNodes.find(n => n.node_id === nodeId);
        
        if (node) {
            setRuleCurrentNodeId(nodeId);
            selectNode(nodeId, node.name);
            
            // 同时加载示例答案
            setCurrentSelectedNodeIdForExampleAnswer(nodeId);
            selectNodeForExampleAnswer(nodeId);
        }
    });
    
    // 加载节点列表
    loadNodes();
    
    // 添加节点按钮点击事件
    if (addNodeBtn) {
        addNodeBtn.addEventListener('click', openAddNodeModal);
    }
    
    // 搜索功能
    if (searchBtn && nodeSearchInput) {
        searchBtn.addEventListener('click', searchNodes);
        nodeSearchInput.addEventListener('keyup', function(e) {
            if (e.key === 'Enter') {
                searchNodes();
            }
        });
    }
    
    // 规则管理按钮
    if (addRuleBtn) {
        addRuleBtn.addEventListener('click', openAddRuleModal);
    }
    
    // 初始化音频管理
    initAudioManagement();
    
    // 初始化節點名稱音訊管理
    initNodeNameAudioManagement();
    
    // 设置音频管理事件
    const generateAudioBtn = document.getElementById('generate-audio-btn');
    if (generateAudioBtn) {
        generateAudioBtn.addEventListener('click', generateAudio);
    }
    
    const closeAudioModal = document.getElementById('close-audio-modal');
    const closeAudioManagementBtn = document.getElementById('close-audio-management');
    if (closeAudioModal) {
        closeAudioModal.addEventListener('click', closeAudioManagement);
    }
    if (closeAudioManagementBtn) {
        closeAudioManagementBtn.addEventListener('click', closeAudioManagement);
    }
});
