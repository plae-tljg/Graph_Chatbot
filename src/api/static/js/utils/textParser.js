/**
 * 文本解析工具模块
 * 用于解析转义字符和格式化文本内容
 */

export class TextParser {
    /**
     * 解析转义字符
     * @param {string} text - 需要解析的文本
     * @returns {string} 解析后的文本
     */
    static parseEscapeChars(text) {
        if (!text || typeof text !== 'string') {
            return text;
        }
        // 解析常见的转义字符
        return text
            .replace(/\\n/g, '\n')
            .replace(/\\t/g, '\t')
            .replace(/\\r/g, '\r')
            .replace(/\\"/g, '"')
            .replace(/\\'/g, "'")
            .replace(/\\\\/g, '\\');
    }

    /**
     * 格式化对象为可读的 JSON 字符串，同时解析转义字符
     * @param {Object} obj - 要格式化的对象
     * @param {Object} options - 格式化选项
     * @returns {string} 格式化后的字符串
     */
    static formatObject(obj, options = {}) {
        const { parseStrings = true, indent = 2 } = options;
        
        if (!obj || typeof obj !== 'object') {
            return String(obj);
        }

        // 深度复制对象并解析字符串字段
        const processed = this.deepParseStrings(obj, parseStrings);
        
        // 转换为 JSON 字符串
        const jsonString = JSON.stringify(processed, null, indent);
        
        // 如果 parseStrings 为 true，需要再次解析 JSON 字符串中的转义字符
        // 因为 JSON.stringify 会转义，我们需要在显示时解析
        if (parseStrings) {
            return this.parseEscapeChars(jsonString);
        }
        
        return jsonString;
    }

    /**
     * 深度遍历对象，解析所有字符串字段中的转义字符
     * @param {any} obj - 要处理的对象
     * @param {boolean} parseStrings - 是否解析字符串
     * @returns {any} 处理后的对象
     */
    static deepParseStrings(obj, parseStrings = true) {
        if (!parseStrings) {
            return obj;
        }

        if (typeof obj === 'string') {
            return this.parseEscapeChars(obj);
        }

        if (Array.isArray(obj)) {
            return obj.map(item => this.deepParseStrings(item, parseStrings));
        }

        if (obj && typeof obj === 'object') {
            const result = {};
            for (const [key, value] of Object.entries(obj)) {
                result[key] = this.deepParseStrings(value, parseStrings);
            }
            return result;
        }

        return obj;
    }

    /**
     * 解析 JSON 字符串值中的转义字符，用于显示
     * 这个方法会找到 JSON 中的字符串值，并解析其中的转义字符
     * 注意：这会破坏 JSON 的有效性，但可以正确显示内容
     * @param {string} jsonString - JSON 字符串
     * @returns {string} 解析后的字符串（不再是有效的 JSON，但可以正确显示）
     */
    static parseJSONStringValues(jsonString) {
        // 匹配 JSON 中的字符串值："..."（包括转义字符）
        // 使用更精确的正则表达式来匹配 JSON 字符串值
        // 这个正则表达式会匹配完整的 JSON 字符串值，包括其中的所有转义字符
        return jsonString.replace(/"((?:[^"\\]|\\.)*)"/g, (match, content) => {
            // content 是字符串值的内容（不包含引号）
            // 在 JSON 中，转义字符被表示为 \\n, \\t 等
            // 我们需要解析这些转义序列为实际的字符
            
            // 先处理 \\\\（转义的反斜杠），避免影响其他转义字符
            let parsed = content.replace(/\\\\/g, '\u0001'); // 临时标记
            
            // 解析其他转义序列
            parsed = parsed.replace(/\\n/g, '\n');
            parsed = parsed.replace(/\\t/g, '\t');
            parsed = parsed.replace(/\\r/g, '\r');
            parsed = parsed.replace(/\\"/g, '"');
            parsed = parsed.replace(/\\'/g, "'");
            
            // 恢复转义的反斜杠
            parsed = parsed.replace(/\u0001/g, '\\');
            
            // 重新构建字符串值
            // 由于我们要显示实际的换行符，我们需要保持引号，但内容中的换行符会被正确显示
            // 注意：这会使 JSON 无效，但由于我们使用 <pre> 标签和 textContent，换行符会被正确显示
            return '"' + parsed + '"';
        });
    }

    /**
     * 格式化详情内容用于显示
     * 先转换为 JSON，然后解析 JSON 字符串值中的转义字符以便正确显示
     * @param {Object} record - 记录对象
     * @param {string} label - 记录标签
     * @returns {string} 格式化后的内容
     */
    static formatDetailForDisplay(record, label) {
        if (!record) {
            return '';
        }

        // 先转换为格式化的 JSON 字符串
        let jsonString = JSON.stringify(record, null, 2);
        
        // 解析 JSON 字符串值中的转义字符，使其在显示时正确显示换行等字符
        jsonString = this.parseJSONStringValues(jsonString);
        
        return jsonString;
    }
}

