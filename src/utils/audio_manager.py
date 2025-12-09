#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
音频文件管理模块
处理音频文件的生成、版本管理和文件操作
"""

from pathlib import Path
from typing import List, Dict, Optional, Tuple
import shutil
import json
import subprocess
import tempfile
import os
from datetime import datetime


class AudioManager:
    """音频文件管理器"""
    
    def __init__(self, project_root: Path, audio_config: Dict):
        """
        初始化音频管理器
        
        Args:
            project_root: 项目根目录路径
            audio_config: 音频配置字典
        """
        self.project_root = project_root
        self.output_dir = project_root / audio_config.get('output_directory', 'data/sounds')
        self.backup_dir = self.output_dir / 'node_bak'
        self.filename_pattern = audio_config.get('filename_pattern', 'node{:03d}.wav')
        
        # 确保目录存在
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.backup_dir.mkdir(parents=True, exist_ok=True)
    
    def get_audio_filename(self, node_id: int) -> str:
        """生成音频文件名"""
        return self.filename_pattern.format(node_id)
    
    def get_current_audio_path(self, node_id: int) -> Path:
        """获取当前使用的音频文件路径"""
        filename = self.get_audio_filename(node_id)
        return self.output_dir / filename
    
    def get_backup_audio_path(self, node_id: int, version: Optional[str] = None) -> Path:
        """
        获取备份音频文件路径
        
        Args:
            node_id: 节点ID
            version: 版本标识（时间戳），如果为None则生成新的
        
        Returns:
            备份文件路径
        """
        filename = self.get_audio_filename(node_id)
        if version:
            # 使用指定版本
            base_name = filename.rsplit('.', 1)[0]
            ext = filename.rsplit('.', 1)[1]
            versioned_filename = f"{base_name}_{version}.{ext}"
        else:
            # 生成新版本（使用时间戳）
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            base_name = filename.rsplit('.', 1)[0]
            ext = filename.rsplit('.', 1)[1]
            versioned_filename = f"{base_name}_{timestamp}.{ext}"
        
        return self.backup_dir / versioned_filename
    
    def save_generated_audio(self, node_id: int, audio_data: bytes, version: Optional[str] = None) -> Tuple[Path, str]:
        """
        保存生成的音频到备份目录
        
        Args:
            node_id: 节点ID
            audio_data: 音频二进制数据
            version: 版本标识，如果为None则自动生成
        
        Returns:
            (文件路径, 版本标识)
        """
        if version is None:
            version = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        backup_path = self.get_backup_audio_path(node_id, version)

        # 确保音频符合 Asterisk 要求（8kHz, 单声道, PCM 16bit）
        audio_data = self.convert_to_asterisk(audio_data)
        
        # 确保备份目录存在
        backup_path.parent.mkdir(parents=True, exist_ok=True)
        
        # 保存音频文件
        with open(backup_path, 'wb') as f:
            f.write(audio_data)
        
        # 验证文件是否成功保存
        if not backup_path.exists():
            raise IOError(f"文件保存失败: {backup_path}")
        
        if backup_path.stat().st_size == 0:
            raise IOError(f"保存的文件大小为0: {backup_path}")
        
        print(f"音频已保存到: {backup_path} (大小: {backup_path.stat().st_size} 字节)")
        
        return backup_path, version

    def convert_to_asterisk(self, audio_data: bytes) -> bytes:
        """
        将音频转换为 Asterisk 兼容格式（8kHz、单声道、16-bit PCM）
        优先使用 ffmpeg，如不可用则返回原始数据
        """
        try:
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp_in:
                tmp_in.write(audio_data)
                tmp_in_path = tmp_in.name

            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp_out:
                tmp_out_path = tmp_out.name

            cmd = [
                "ffmpeg",
                "-y",
                "-i", tmp_in_path,
                "-ar", "8000",  # 8 kHz
                "-ac", "1",     # 单声道
                "-sample_fmt", "s16",  # 16-bit PCM
                tmp_out_path
            ]

            result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)

            with open(tmp_out_path, "rb") as f:
                converted_data = f.read()

            return converted_data if converted_data else audio_data
        except FileNotFoundError:
            print("警告: 未找到 ffmpeg，跳过音频转换。")
            return audio_data
        except subprocess.CalledProcessError as e:
            print("警告: ffmpeg 转换失败，使用原始音频。", e.stderr.decode(errors="ignore"))
            return audio_data
        finally:
            for path in locals().get('tmp_in_path', ''), locals().get('tmp_out_path', ''):
                if path and os.path.exists(path):
                    try:
                        os.remove(path)
                    except OSError:
                        pass

    # 向后兼容私有方法名（若其他模块已引用）
    def _convert_to_asterisk_format(self, audio_data: bytes) -> bytes:
        return self.convert_to_asterisk(audio_data)

    def save_shared_audio(self, key: str, filename: str, audio_data: bytes, version: Optional[str] = None, 
                         custom_path: Optional[str] = None, custom_backup_dir: Optional[str] = None,
                         auto_replace: bool = True) -> Tuple[Path, str, Path]:
        """
        保存共享音频（如 node_start 等），自动备份旧文件并转换格式
        返回 (目标路径, 版本号, 版本文件路径)
        
        Args:
            key: 音频键名
            filename: 文件名
            audio_data: 音频数据
            version: 版本号（可选）
            custom_path: 自定义路径（相对于 output_dir），如 'musiconhold'
            custom_backup_dir: 自定义备份目录（相对于 output_dir），如 'musiconhold/node_bak'
            auto_replace: 是否自动替换当前文件（默认True，False时只保存到备份目录）
        """
        # 确定目标路径
        if custom_path:
            target_path = self.output_dir / custom_path / filename
        else:
            target_path = self.output_dir / filename
        
        # 确定备份目录
        if custom_backup_dir:
            shared_backup_dir = self.output_dir / custom_backup_dir
        else:
            shared_backup_dir = self.backup_dir / 'shared' / key
        shared_backup_dir.mkdir(parents=True, exist_ok=True)

        if version is None:
            version = datetime.now().strftime('%Y%m%d_%H%M%S')

        base_name = Path(filename).stem
        ext = Path(filename).suffix or '.wav'
        version_filename = f"{base_name}_{version}{ext}"
        version_path = shared_backup_dir / version_filename

        # 转换并保存版本文件
        audio_data = self.convert_to_asterisk(audio_data)
        with open(version_path, 'wb') as f:
            f.write(audio_data)

        if not version_path.exists() or version_path.stat().st_size == 0:
            raise IOError(f"共享音频版本保存失败: {version_path}")

        # 如果自动替换，则备份旧文件并覆盖当前文件
        if auto_replace:
            # 备份旧文件（标记 current 版本）
            if target_path.exists():
                backup_stamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                current_backup = shared_backup_dir / f"{base_name}_current_{backup_stamp}{ext}"
                shutil.copy2(target_path, current_backup)

            # 覆盖当前文件
            target_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(version_path, target_path)

        return target_path, version, version_path

    def get_shared_audio_versions(self, key: str, filename: str, 
                                  custom_path: Optional[str] = None, custom_backup_dir: Optional[str] = None) -> List[Dict]:
        """
        获取共享音频的所有版本
        
        Args:
            key: 音频键名
            filename: 文件名
            custom_path: 自定义路径（相对于 output_dir），如 'musiconhold'
            custom_backup_dir: 自定义备份目录（相对于 output_dir），如 'musiconhold/node_bak'
        """
        versions = []
        # 确定目标路径
        if custom_path:
            target_path = self.output_dir / custom_path / filename
        else:
            target_path = self.output_dir / filename
        
        base_name = Path(filename).stem
        ext = Path(filename).suffix or '.wav'

        # 当前版本
        if target_path.exists():
            stat = target_path.stat()
            versions.append({
                'version': 'current',
                'path': str(target_path),
                'is_current': True,
                'created_time': datetime.fromtimestamp(stat.st_mtime).isoformat(),
                'size': stat.st_size
            })

        # 确定备份目录
        if custom_backup_dir:
            shared_backup_dir = self.output_dir / custom_backup_dir
        else:
            shared_backup_dir = self.backup_dir / 'shared' / key
        
        if shared_backup_dir.exists():
            for backup_file in sorted(shared_backup_dir.glob(f"{base_name}_*{ext}")):
                version = backup_file.stem.replace(f"{base_name}_", "")
                stat = backup_file.stat()
                versions.append({
                    'version': version,
                    'path': str(backup_file),
                    'is_current': False,
                    'created_time': datetime.fromtimestamp(stat.st_mtime).isoformat(),
                    'size': stat.st_size
                })

        versions.sort(key=lambda x: x['created_time'], reverse=True)
        return versions

    def confirm_shared_audio_version(self, key: str, filename: str, version: str,
                                     custom_path: Optional[str] = None, custom_backup_dir: Optional[str] = None) -> bool:
        """
        确认某个共享音频版本为当前版本
        
        Args:
            key: 音频键名
            filename: 文件名
            version: 版本号
            custom_path: 自定义路径（相对于 output_dir），如 'musiconhold'
            custom_backup_dir: 自定义备份目录（相对于 output_dir），如 'musiconhold/node_bak'
        """
        if version == 'current':
            return True

        version_path = self.get_shared_version_path(key, filename, version, custom_backup_dir)
        if not version_path or not version_path.exists():
            return False

        # 确定目标路径
        if custom_path:
            target_path = self.output_dir / custom_path / filename
        else:
            target_path = self.output_dir / filename
        target_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(version_path, target_path)
        return True

    def get_shared_version_path(self, key: str, filename: str, version: str, 
                                custom_backup_dir: Optional[str] = None) -> Optional[Path]:
        """
        获取共享音频版本文件路径
        
        Args:
            key: 音频键名
            filename: 文件名
            version: 版本号
            custom_backup_dir: 自定义备份目录（相对于 output_dir），如 'musiconhold/node_bak'
        """
        base_name = Path(filename).stem
        ext = Path(filename).suffix or '.wav'
        
        # 确定备份目录
        if custom_backup_dir:
            shared_backup_dir = self.output_dir / custom_backup_dir
        else:
            shared_backup_dir = self.backup_dir / 'shared' / key
        
        potential = shared_backup_dir / f"{base_name}_{version}{ext}"
        if potential.exists():
            return potential

        # 容错：查找以版本号开头的文件
        matches = list(shared_backup_dir.glob(f"{base_name}_{version}*.{ext.strip('.')}"))
        return matches[0] if matches else None
    
    def confirm_audio_version(self, node_id: int, version: str) -> bool:
        """
        确认使用某个版本的音频（将其设为当前版本）
        
        Args:
            node_id: 节点ID
            version: 版本标识
        
        Returns:
            是否成功
        """
        try:
            # 查找备份文件
            backup_path = self.get_backup_audio_path(node_id, version)
            if not backup_path.exists():
                return False
            
            # 备份当前文件（如果存在）
            current_path = self.get_current_audio_path(node_id)
            if current_path.exists():
                current_version = datetime.now().strftime('%Y%m%d_%H%M%S')
                current_backup = self.get_backup_audio_path(node_id, f"old_{current_version}")
                shutil.copy2(current_path, current_backup)
            
            # 复制选定的版本到当前目录
            shutil.copy2(backup_path, current_path)
            
            return True
        except Exception as e:
            print(f"确认音频版本失败: {e}")
            return False
    
    def get_audio_versions(self, node_id: int) -> List[Dict]:
        """
        获取节点的所有音频版本
        
        Args:
            node_id: 节点ID
        
        Returns:
            版本列表，每个版本包含：version, path, is_current, created_time
        """
        versions = []
        filename_base = self.get_audio_filename(node_id).rsplit('.', 1)[0]
        current_path = self.get_current_audio_path(node_id)
        is_current_exists = current_path.exists()
        
        # 检查当前版本
        if is_current_exists:
            stat = current_path.stat()
            versions.append({
                'version': 'current',
                'path': str(current_path),
                'is_current': True,
                'created_time': datetime.fromtimestamp(stat.st_mtime).isoformat(),
                'size': stat.st_size
            })
        
        # 查找所有备份版本（包括带版本号和不带版本号的）
        # 首先查找带下划线的版本文件（node003_xxx.wav）
        for backup_file in self.backup_dir.glob(f"{filename_base}_*.wav"):
            try:
                # 从文件名提取版本
                version = backup_file.stem.replace(f"{filename_base}_", "")
                stat = backup_file.stat()
                
                versions.append({
                    'version': version,
                    'path': str(backup_file),
                    'is_current': False,
                    'created_time': datetime.fromtimestamp(stat.st_mtime).isoformat(),
                    'size': stat.st_size
                })
            except Exception as e:
                print(f"处理备份文件失败 {backup_file}: {e}")
        
        # 也查找直接复制到备份目录的文件（node003.wav格式，没有版本号）
        direct_backup = self.backup_dir / self.get_audio_filename(node_id)
        if direct_backup.exists() and not is_current_exists:
            try:
                stat = direct_backup.stat()
                versions.append({
                    'version': 'backup',
                    'path': str(direct_backup),
                    'is_current': False,
                    'created_time': datetime.fromtimestamp(stat.st_mtime).isoformat(),
                    'size': stat.st_size
                })
            except Exception as e:
                print(f"处理直接备份文件失败 {direct_backup}: {e}")
        
        # 按创建时间排序（最新的在前）
        versions.sort(key=lambda x: x['created_time'], reverse=True)
        
        return versions
    
    def delete_audio_version(self, node_id: int, version: str) -> bool:
        """
        删除指定版本的音频
        
        Args:
            node_id: 节点ID
            version: 版本标识
        
        Returns:
            是否成功
        """
        try:
            if version == 'current':
                # 删除当前版本
                current_path = self.get_current_audio_path(node_id)
                if current_path.exists():
                    current_path.unlink()
            else:
                # 删除备份版本
                backup_path = self.get_backup_audio_path(node_id, version)
                if backup_path.exists():
                    backup_path.unlink()
            
            return True
        except Exception as e:
            print(f"删除音频版本失败: {e}")
            return False
    
    def get_audio_file_path(self, node_id: int, version: str) -> Optional[Path]:
        """
        获取音频文件的完整路径
        
        Args:
            node_id: 节点ID
            version: 版本标识（'current' 或时间戳版本）
        
        Returns:
            文件路径，如果不存在则返回None
        """
        if version == 'current':
            path = self.get_current_audio_path(node_id)
        else:
            # 尝试直接使用版本号查找
            path = self.get_backup_audio_path(node_id, version)
            # 如果不存在，尝试查找所有匹配的文件
            if not path.exists():
                filename_base = self.get_audio_filename(node_id).rsplit('.', 1)[0]
                # 查找所有匹配的备份文件
                matching_files = list(self.backup_dir.glob(f"{filename_base}_{version}.wav"))
                if matching_files:
                    path = matching_files[0]
                else:
                    # 如果还是找不到，尝试查找所有以该版本号开头的文件
                    matching_files = list(self.backup_dir.glob(f"{filename_base}_{version}*.wav"))
                    if matching_files:
                        path = matching_files[0]
        
        return path if path.exists() else None
    
    def get_node_name_audio_filename(self, node_id: int, node_name_config: Dict) -> str:
        """生成节点名称音频文件名"""
        filename_pattern = node_name_config.get("filename_pattern", "node_name_{node_id}.wav")
        return filename_pattern.format(node_id=node_id)
    
    def get_node_name_audio_dir(self, node_name_config: Dict) -> Path:
        """获取节点名称音频目录"""
        directory = node_name_config.get("directory", "data/sounds/node_names")
        return self.project_root / directory
    
    def get_current_node_name_audio_path(self, node_id: int, node_name_config: Dict) -> Path:
        """获取当前使用的节点名称音频文件路径"""
        node_name_dir = self.get_node_name_audio_dir(node_name_config)
        filename = self.get_node_name_audio_filename(node_id, node_name_config)
        return node_name_dir / filename
    
    def get_node_name_audio_backup_dir(self, node_name_config: Dict) -> Path:
        """获取节点名称音频备份目录"""
        node_name_dir = self.get_node_name_audio_dir(node_name_config)
        backup_dir = node_name_dir / 'node_name_bak'
        backup_dir.mkdir(parents=True, exist_ok=True)
        return backup_dir
    
    def save_node_name_audio(self, node_id: int, audio_data: bytes, node_name_config: Dict, 
                             version: Optional[str] = None) -> Tuple[Path, str, Path]:
        """
        保存节点名称音频，自动备份旧文件并转换格式
        返回 (目标路径, 版本号, 版本文件路径)
        
        Args:
            node_id: 节点ID
            audio_data: 音频数据
            node_name_config: 节点名称音频配置
            version: 版本号（可选）
        """
        node_name_dir = self.get_node_name_audio_dir(node_name_config)
        backup_dir = self.get_node_name_audio_backup_dir(node_name_config)
        filename = self.get_node_name_audio_filename(node_id, node_name_config)
        target_path = node_name_dir / filename
        
        if version is None:
            version = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        base_name = Path(filename).stem
        ext = Path(filename).suffix or '.wav'
        version_filename = f"{base_name}_{version}{ext}"
        version_path = backup_dir / version_filename
        
        # 转换并保存版本文件
        audio_data = self.convert_to_asterisk(audio_data)
        with open(version_path, 'wb') as f:
            f.write(audio_data)
        
        if not version_path.exists() or version_path.stat().st_size == 0:
            raise IOError(f"节点名称音频版本保存失败: {version_path}")
        
        # 备份旧文件（标记 current 版本）
        if target_path.exists():
            backup_stamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            current_backup = backup_dir / f"{base_name}_current_{backup_stamp}{ext}"
            shutil.copy2(target_path, current_backup)
        
        # 覆盖当前文件
        target_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(version_path, target_path)
        
        return target_path, version, version_path
    
    def get_node_name_audio_versions(self, node_id: int, node_name_config: Dict) -> List[Dict]:
        """
        获取节点名称音频的所有版本
        
        Args:
            node_id: 节点ID
            node_name_config: 节点名称音频配置
            
        Returns:
            版本列表，每个版本包含：version, path, is_current, created_time, size
        """
        versions = []
        filename = self.get_node_name_audio_filename(node_id, node_name_config)
        base_name = Path(filename).stem
        ext = Path(filename).suffix or '.wav'
        current_path = self.get_current_node_name_audio_path(node_id, node_name_config)
        backup_dir = self.get_node_name_audio_backup_dir(node_name_config)
        
        # 检查当前版本
        if current_path.exists():
            stat = current_path.stat()
            versions.append({
                'version': 'current',
                'path': str(current_path),
                'is_current': True,
                'created_time': datetime.fromtimestamp(stat.st_mtime).isoformat(),
                'size': stat.st_size
            })
        
        # 查找所有备份版本
        if backup_dir.exists():
            for backup_file in sorted(backup_dir.glob(f"{base_name}_*{ext}"), reverse=True):
                try:
                    # 从文件名提取版本
                    version = backup_file.stem.replace(f"{base_name}_", "")
                    # 跳过 current_ 开头的备份文件
                    if version.startswith('current_'):
                        continue
                    stat = backup_file.stat()
                    versions.append({
                        'version': version,
                        'path': str(backup_file),
                        'is_current': False,
                        'created_time': datetime.fromtimestamp(stat.st_mtime).isoformat(),
                        'size': stat.st_size
                    })
                except Exception as e:
                    print(f"处理备份文件失败 {backup_file}: {e}")
        
        versions.sort(key=lambda x: x['created_time'], reverse=True)
        return versions
    
    def confirm_node_name_audio_version(self, node_id: int, version: str, node_name_config: Dict) -> bool:
        """
        确认某个节点名称音频版本为当前版本
        
        Args:
            node_id: 节点ID
            version: 版本号
            node_name_config: 节点名称音频配置
        """
        if version == 'current':
            return True
        
        backup_dir = self.get_node_name_audio_backup_dir(node_name_config)
        filename = self.get_node_name_audio_filename(node_id, node_name_config)
        base_name = Path(filename).stem
        ext = Path(filename).suffix or '.wav'
        version_path = backup_dir / f"{base_name}_{version}{ext}"
        
        if not version_path.exists():
            return False
        
        target_path = self.get_current_node_name_audio_path(node_id, node_name_config)
        target_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(version_path, target_path)
        return True
    
    def get_node_name_audio_file_path(self, node_id: int, version: str, node_name_config: Dict) -> Optional[Path]:
        """
        获取节点名称音频文件的完整路径
        
        Args:
            node_id: 节点ID
            version: 版本标识（'current' 或时间戳版本）
            node_name_config: 节点名称音频配置
        """
        if version == 'current':
            path = self.get_current_node_name_audio_path(node_id, node_name_config)
        else:
            backup_dir = self.get_node_name_audio_backup_dir(node_name_config)
            filename = self.get_node_name_audio_filename(node_id, node_name_config)
            base_name = Path(filename).stem
            ext = Path(filename).suffix or '.wav'
            path = backup_dir / f"{base_name}_{version}{ext}"
        
        return path if path.exists() else None

