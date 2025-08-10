import os
from pathlib import Path
from typing import List, Union

class TreeDisplay:
    def __init__(self, max_depth: int = None):
        """
        初始化TreeDisplay
        
        Args:
            max_depth: 最大显示层数，None表示不限制
        """
        self.max_depth = max_depth
        self.tree_chars = {
            'branch': '├── ',
            'last_branch': '└── ',
            'vertical': '│   ',
            'space': '    '
        }
    
    def display_tree(self, paths: List[str], base_path: str = '.') -> str:
        """
        显示指定路径列表的树状结构
        
        Args:
            paths: 要显示的路径列表
            base_path: 基础路径
            
        Returns:
            树状结构字符串
        """
        result = []
        base_path = Path(base_path).resolve()
        
        # 处理路径列表
        processed_paths = []
        for path in paths:
            full_path = base_path / path
            if full_path.exists():
                processed_paths.append((path, full_path))
            else:
                result.append(f"❌ {path} (不存在)")
        
        # 按路径排序
        processed_paths.sort(key=lambda x: x[0])
        
        # 生成树状结构
        for i, (relative_path, full_path) in enumerate(processed_paths):
            is_last = i == len(processed_paths) - 1
            
            if full_path.is_file():
                # 显示文件
                prefix = self.tree_chars['last_branch'] if is_last else self.tree_chars['branch']
                result.append(f"{prefix}📄 {relative_path}")
            elif full_path.is_dir():
                # 显示文件夹
                prefix = self.tree_chars['last_branch'] if is_last else self.tree_chars['branch']
                result.append(f"{prefix}📁 {relative_path}/")
                
                # 递归显示文件夹内容
                if self.max_depth is None or self.max_depth > 1:
                    sub_tree = self._display_directory(
                        full_path, 
                        depth=1, 
                        parent_prefix=self.tree_chars['space'] if is_last else self.tree_chars['vertical']
                    )
                    result.extend(sub_tree)
        
        return '\n'.join(result)
    
    def _display_directory(self, dir_path: Path, depth: int, parent_prefix: str = '') -> List[str]:
        """
        递归显示目录内容
        
        Args:
            dir_path: 目录路径
            depth: 当前深度
            parent_prefix: 父级前缀
            
        Returns:
            目录内容的字符串列表
        """
        if self.max_depth is not None and depth >= self.max_depth:
            return []
        
        result = []
        try:
            items = sorted(dir_path.iterdir(), key=lambda x: (x.is_file(), x.name.lower()))
            
            for i, item in enumerate(items):
                is_last = i == len(items) - 1
                
                if is_last:
                    current_prefix = parent_prefix + self.tree_chars['last_branch']
                    next_parent_prefix = parent_prefix + self.tree_chars['space']
                else:
                    current_prefix = parent_prefix + self.tree_chars['branch']
                    next_parent_prefix = parent_prefix + self.tree_chars['vertical']
                
                if item.is_file():
                    result.append(f"{current_prefix}📄 {item.name}")
                elif item.is_dir():
                    result.append(f"{current_prefix}📁 {item.name}/")
                    
                    # 递归显示子目录
                    if self.max_depth is None or depth + 1 < self.max_depth:
                        sub_items = self._display_directory(item, depth + 1, next_parent_prefix)
                        result.extend(sub_items)
        
        except PermissionError:
            result.append(f"{parent_prefix}❌ 权限不足")
        
        return result

def create_test_structure():
    """创建测试文件结构"""
    base_dir = Path('test_project')
    
    # 创建目录结构
    directories = [
        'fuck_trump',
        'ai_models',
        'prompts',
        'fuck_trump/subdir1',
        'fuck_trump/subdir2',
        'ai_models/utils'
    ]
    
    files = [
        'ai_models/agent_class.py',
        'ai_models/fo_model_asy.py',
        'ai_models/utils/helper.py',
        'prompts/trans_template.txt',
        'fuck_trump/main.py',
        'fuck_trump/config.json',
        'fuck_trump/subdir1/test1.py',
        'fuck_trump/subdir2/test2.py',
        'README.md'
    ]
    
    # 创建目录
    for directory in directories:
        (base_dir / directory).mkdir(parents=True, exist_ok=True)
    
    # 创建文件
    for file_path in files:
        file_full_path = base_dir / file_path
        file_full_path.parent.mkdir(parents=True, exist_ok=True)
        file_full_path.write_text(f"# Content of {file_path}\n")
    
    print(f"✅ 测试文件结构已创建在: {base_dir.absolute()}")
    return base_dir

def test_tree_display():
    """测试TreeDisplay功能"""
    
    # 创建测试文件结构
    test_dir = create_test_structure()
    
    # 设置要展示的文件路径
    tree_path = [
        'fuck_trump',
        'ai_models/agent_class.py',
        'ai_models/fo_model_asy.py',
        'prompts/trans_template.txt',
        'ai_models',  # 添加整个目录
        'nonexistent_file.txt'  # 不存在的文件
    ]
    
    print("=" * 50)
    print("测试1: 无深度限制")
    print("=" * 50)
    tree_display = TreeDisplay()
    result = tree_display.display_tree(tree_path, str(test_dir))
    print(result)
    
    print("\n" + "=" * 50)
    print("测试2: 限制深度为2层")
    print("=" * 50)
    tree_display_limited = TreeDisplay(max_depth=2)
    result_limited = tree_display_limited.display_tree(tree_path, str(test_dir))
    print(result_limited)
    
    print("\n" + "=" * 50)
    print("测试3: 限制深度为1层")
    print("=" * 50)
    tree_display_shallow = TreeDisplay(max_depth=1)
    result_shallow = tree_display_shallow.display_tree(tree_path, str(test_dir))
    print(result_shallow)

def simple_usage_example():
    """简单使用示例"""
    print("\n" + "=" * 50)
    print("简单使用示例")
    print("=" * 50)
    
    # 你的原始路径列表
    tree_path = [
        'fuck_trump',
        'ai_models/agent_class.py',
        'ai_models/fo_model_asy.py',
        'prompts/trans_template.txt',
    ]
    
    # 创建TreeDisplay实例，限制显示3层
    tree_display = TreeDisplay(max_depth=3)
    
    # 显示树状结构（假设在当前目录下）
    result = tree_display.display_tree(tree_path, '.')
    print("当前目录下的文件树:")
    print(result)

if __name__ == "__main__":
    # 运行测试
    test_tree_display()
    
    # 运行简单示例
    simple_usage_example()
    
    print("\n" + "=" * 50)
    print("使用说明:")
    print("=" * 50)
    print("1. TreeDisplay(max_depth=None) - 创建树显示器，可选择限制深度")
    print("2. display_tree(paths, base_path) - 显示指定路径的树状结构")
    print("3. 📁 表示文件夹，📄 表示文件，❌ 表示不存在的路径")
    print("4. 支持相对路径和绝对路径")
