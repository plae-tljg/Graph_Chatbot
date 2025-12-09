/**
 * 可调整大小的面板系统
 * 提供类似终端分割的调整大小功能
 */

export class ResizablePanels {
    constructor(containerSelector, options = {}) {
        this.container = document.querySelector(containerSelector);
        if (!this.container) {
            console.error(`Container not found: ${containerSelector}`);
            return;
        }

        this.options = {
            minSize: options.minSize || 100,
            handleWidth: options.handleWidth || 4,
            storageKey: options.storageKey || null,
            ...options
        };

        this.panels = [];
        this.handles = [];
        this.isResizing = false;
        this.currentHandle = null;
        this.startX = 0;
        this.startY = 0;
        this.startSizes = [];

        this.init();
    }

    /**
     * 初始化可调整大小的面板
     */
    init() {
        // 查找所有面板
        this.panels = Array.from(this.container.querySelectorAll('.resizable-panel'));
        
        if (this.panels.length < 2) {
            console.warn('需要至少 2 个面板才能调整大小');
            return;
        }

        // 设置容器样式
        this.container.style.display = 'flex';
        this.container.style.gap = '0';
        
        // 设置面板样式
        const isVertical = this.container.classList.contains('resizable-vertical');
        this.panels.forEach(panel => {
            panel.style.flex = '1 1 0%'; // 使用 flex-basis 0% 以便更好地控制大小
            if (isVertical) {
                panel.style.minHeight = `${this.options.minSize}px`;
            } else {
                panel.style.minWidth = `${this.options.minSize}px`;
            }
        });

        // 创建调整手柄
        this.createHandles();
        
        // 恢复保存的大小
        if (this.options.storageKey) {
            this.restoreSizes();
        }

        // 绑定事件
        this.bindEvents();
    }

    /**
     * 创建调整手柄
     */
    createHandles() {
        for (let i = 0; i < this.panels.length - 1; i++) {
            const handle = document.createElement('div');
            handle.className = 'resize-handle';
            handle.dataset.index = i;
            
            // 根据布局方向设置样式
            const isVertical = this.container.classList.contains('resizable-vertical');
            if (isVertical) {
                handle.classList.add('resize-handle-vertical');
            } else {
                handle.classList.add('resize-handle-horizontal');
            }
            
            this.handles.push(handle);
            // 插入到手柄后面的面板之前
            const nextPanel = this.panels[i + 1];
            if (nextPanel && nextPanel.parentNode) {
                nextPanel.parentNode.insertBefore(handle, nextPanel);
            }
        }
    }

    /**
     * 绑定事件
     */
    bindEvents() {
        this.handles.forEach((handle, index) => {
            handle.addEventListener('mousedown', (e) => {
                e.preventDefault();
                e.stopPropagation();
                this.startResize(e, index);
            });
        });

        // 使用捕获阶段确保事件能够被处理
        document.addEventListener('mousemove', (e) => this.handleResize(e), true);
        document.addEventListener('mouseup', () => this.stopResize(), true);
    }

    /**
     * 开始调整大小
     */
    startResize(e, handleIndex) {
        e.preventDefault();
        this.isResizing = true;
        this.currentHandle = handleIndex;
        this.startX = e.clientX;
        this.startY = e.clientY;
        
        // 记录当前所有面板的大小
        this.startSizes = this.panels.map(panel => {
            const isVertical = this.container.classList.contains('resizable-vertical');
            return isVertical ? panel.offsetHeight : panel.offsetWidth;
        });

        document.body.style.cursor = this.container.classList.contains('resizable-vertical') 
            ? 'row-resize' 
            : 'col-resize';
        document.body.style.userSelect = 'none';
    }

    /**
     * 处理调整大小
     */
    handleResize(e) {
        if (!this.isResizing) return;

        e.preventDefault();
        e.stopPropagation();

        const isVertical = this.container.classList.contains('resizable-vertical');
        const delta = isVertical ? e.clientY - this.startY : e.clientX - this.startX;
        
        const panel1 = this.panels[this.currentHandle];
        const panel2 = this.panels[this.currentHandle + 1];

        if (!panel1 || !panel2) return;

        const size1 = this.startSizes[this.currentHandle];
        const size2 = this.startSizes[this.currentHandle + 1];

        const newSize1 = size1 + delta;
        const newSize2 = size2 - delta;

        // 检查最小尺寸限制
        if (newSize1 >= this.options.minSize && newSize2 >= this.options.minSize) {
            if (isVertical) {
                // 垂直布局：调整高度
                panel1.style.flex = `0 0 ${newSize1}px`;
                panel1.style.height = `${newSize1}px`;
                panel1.style.maxHeight = `${newSize1}px`;
                panel2.style.flex = `0 0 ${newSize2}px`;
                panel2.style.height = `${newSize2}px`;
                panel2.style.maxHeight = `${newSize2}px`;
            } else {
                // 水平布局：调整宽度
                panel1.style.flex = `0 0 ${newSize1}px`;
                panel1.style.width = `${newSize1}px`;
                panel1.style.maxWidth = `${newSize1}px`;
                panel2.style.flex = `0 0 ${newSize2}px`;
                panel2.style.width = `${newSize2}px`;
                panel2.style.maxWidth = `${newSize2}px`;
            }
        }
    }

    /**
     * 停止调整大小
     */
    stopResize() {
        if (!this.isResizing) return;

        this.isResizing = false;
        this.currentHandle = null;
        document.body.style.cursor = '';
        document.body.style.userSelect = '';

        // 保存大小
        if (this.options.storageKey) {
            this.saveSizes();
        }
    }

    /**
     * 保存面板大小到本地存储
     */
    saveSizes() {
        const sizes = this.panels.map(panel => {
            const isVertical = this.container.classList.contains('resizable-vertical');
            return isVertical ? panel.offsetHeight : panel.offsetWidth;
        });
        localStorage.setItem(this.options.storageKey, JSON.stringify(sizes));
    }

    /**
     * 从本地存储恢复面板大小
     */
    restoreSizes() {
        const saved = localStorage.getItem(this.options.storageKey);
        if (!saved) return;

        try {
            const sizes = JSON.parse(saved);
            const isVertical = this.container.classList.contains('resizable-vertical');
            
            sizes.forEach((size, index) => {
                if (this.panels[index] && size >= this.options.minSize) {
                    if (isVertical) {
                        this.panels[index].style.flex = `0 0 ${size}px`;
                        this.panels[index].style.height = `${size}px`;
                    } else {
                        this.panels[index].style.flex = `0 0 ${size}px`;
                        this.panels[index].style.width = `${size}px`;
                    }
                }
            });
        } catch (e) {
            console.warn('Failed to restore panel sizes:', e);
        }
    }

    /**
     * 切换面板可见性
     */
    togglePanel(panelIndex) {
        if (panelIndex < 0 || panelIndex >= this.panels.length) return;
        
        const panel = this.panels[panelIndex];
        const isHidden = panel.classList.contains('panel-hidden');
        
        if (isHidden) {
            panel.classList.remove('panel-hidden');
            // 恢复之前的大小
            if (this.options.storageKey) {
                this.restoreSizes();
            }
        } else {
            panel.classList.add('panel-hidden');
        }
    }
}

