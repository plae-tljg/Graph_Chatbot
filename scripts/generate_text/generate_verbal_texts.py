#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# python scripts/generate_text/generate_verbal_texts.py --mode all
"""
批量生成并保存普通话口语化文本（节点 + 共享音频，适用于TTS等普通话应用）
"""

import argparse
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.DAL.db.db_factory import db_factory  # noqa: E402
from src.services.verbal_conversion import VerbalService  # noqa: E402
from src.domain.constants.shared_audio import SHARED_AUDIO_FILES, SHARED_AUDIO_MAP  # noqa: E402
from src.utils.load_config import get_shared_audio_texts  # noqa: E402


def process_nodes(service: VerbalService, strategy: str, rule_only: bool):
    repo = db_factory.verbal_text_repo
    phone_repo = db_factory.phone_node_repo
    nodes = phone_repo.get_all_nodes()
    total, updated = 0, 0

    print(f"[INFO] 开始处理 {len(nodes)} 个节点普通话文本（逐个转换中...）")
    for idx, node in enumerate(nodes, 1):
        source = (node.standard_response or '').strip()
        if not source:
            print(f"  - [SKIP] node_id={node.node_id}: 无标准回应，跳过")
            continue
        total += 1
        msg = f"  - [{idx}/{len(nodes)}] 处理节点 {node.node_id}：{source[:25]}"
        print(msg + ("..." if len(source) > 25 else ""))
        start_time = time.time()
        try:
            result = service.convert(source, strategy=strategy, use_llm=not rule_only)
        except Exception as e:
            print(f"    [ERROR] node_id={node.node_id} 转换失败: {e}")
            continue
        repo.upsert_node_text(
            node_id=node.node_id,
            source_text=source,
            rule_text=result.rule_text,
            llm_text=result.llm_text,
            final_text=result.final_text,
            conversion_strategy=result.strategy,
            last_method='llm' if result.llm_used else 'rule'
        )
        elapsed = time.time() - start_time
        print(f"    - 已转换成普通话口语（使用{'LLM' if result.llm_used else '规则'}，耗时{elapsed:.1f}s）")
        updated += 1
    print(f"[INFO] 节点普通话口语文本全部处理完毕，共需处理 {total} 条。实际更新 {updated} 条。")
    return total, updated


def process_shared(service: VerbalService, strategy: str, rule_only: bool):
    repo = db_factory.verbal_text_repo
    overrides = get_shared_audio_texts()
    total, updated = 0, 0

    print(f"[INFO] 开始处理 {len(SHARED_AUDIO_FILES)} 个共享音频普通话文本（逐个转换中...）")
    for idx, item in enumerate(SHARED_AUDIO_FILES, 1):
        key = item['key']
        source = overrides.get(key) or item.get('default_text') or ''
        source = source.strip()
        if not source:
            print(f"  - [SKIP] shared_key={key}: 无原始文本，跳过")
            continue
        total += 1
        msg = f"  - [{idx}/{len(SHARED_AUDIO_FILES)}] 处理共享音频 {key}：{source[:25]}"
        print(msg + ("..." if len(source) > 25 else ""))
        start_time = time.time()
        try:
            result = service.convert(source, strategy=strategy, use_llm=not rule_only)
        except Exception as e:
            print(f"    [ERROR] shared_key={key} 转换失败: {e}")
            continue
        repo.upsert_shared_text(
            shared_key=key,
            source_text=source,
            rule_text=result.rule_text,
            llm_text=result.llm_text,
            final_text=result.final_text,
            conversion_strategy=result.strategy,
            last_method='llm' if result.llm_used else 'rule'
        )
        elapsed = time.time() - start_time
        print(f"    - 已转换成普通话口语（使用{'LLM' if result.llm_used else '规则'}，耗时{elapsed:.1f}s）")
        updated += 1
    print(f"[INFO] 共享音频普通话文本全部处理完毕，共需处理 {total} 条。实际更新 {updated} 条。")
    return total, updated


def main():
    parser = argparse.ArgumentParser(description="批量生成普通话口语文本并写入数据库")
    parser.add_argument('--mode', choices=['nodes', 'shared', 'all'], default='all', help='选择处理对象')
    parser.add_argument('--strategy', choices=['rule_first', 'rule_reference'], default=None, help='转换策略')
    parser.add_argument('--rule-only', action='store_true', help='仅使用规则，不调用LLM')
    args = parser.parse_args()

    service = VerbalService()
    strategy = args.strategy or service.default_strategy

    print("="*40)
    print(f"【普通话口语化文本批量生成】")
    print(f"  - 模式: {args.mode}")
    print(f"  - 策略: {strategy}")
    print(f"  - 仅规则? {'是' if args.rule_only else '否'}")
    print("="*40)
    summary = []

    if args.mode in ('nodes', 'all'):
        print("\n【开始处理节点普通话文本】")
        total, updated = process_nodes(service, strategy, args.rule_only)
        summary.append(f"\n节点文本：处理 {total} 条，更新 {updated} 条")
    if args.mode in ('shared', 'all'):
        print("\n【开始处理共享音频普通话文本】")
        total, updated = process_shared(service, strategy, args.rule_only)
        summary.append(f"\n共享音频文本：处理 {total} 条，更新 {updated} 条")

    print("\n" + ('\n'.join(summary) if summary else '没有可处理的数据。'))
    print("="*40)
    print("全部处理完成！")

if __name__ == "__main__":
    main()

