import matplotlib
matplotlib.use('Agg')  # 使用非GUI后端，避免显示窗口
import matplotlib.pyplot as plt
import openpyxl
import numpy as np
from matplotlib import rcParams

# 设置中文字体
rcParams['font.sans-serif'] = ['SimHei', 'DejaVu Sans']
rcParams['axes.unicode_minus'] = False

def read_data_from_excel():
    """
    从Excel文件读取数据
    数据结构：
    - 5种算法：DFS, BFS, IDS, A*, greedy
    - 3种地图大小：4×4, 5×5, 6×6
    - 箱子数量：3, 4, 5, 6, 7, 8
    
    Excel布局：
    DFS:    Row 4-6   (map size 4, 5, 6)
    BFS:    Row 10-12 (map size 4, 5, 6)
    IDS:    Row 16-18 (map size 4, 5, 6)
    A*:     Row 22-24 (map size 4, 5, 6)
    greedy: Row 28-30 (map size 4, 5, 6)
    """
    excel_file = r'd:\project\MULTI AGENT\data\data.xlsx'
    wb = openpyxl.load_workbook(excel_file)
    ws = wb['Sheet1']
    
    # 数据结构：{算法名: {地图大小: [值]}}
    data = {
        'DFS': {},
        'BFS': {},
        'IDS': {},
        'A*': {},
        'greedy': {}
    }
    
    # 箱子数量
    box_counts = [3, 4, 5, 6, 7, 8]
    
    # 映射：(算法, 地图大小) -> Excel行号
    # 每个算法占3行（地图大小4, 5, 6）
    algorithms_row_map = {
        'DFS': {4: 4, 5: 5, 6: 6},
        'BFS': {4: 10, 5: 11, 6: 12},
        'IDS': {4: 16, 5: 17, 6: 18},
        'A*': {4: 22, 5: 23, 6: 24},
        'greedy': {4: 28, 5: 29, 6: 30}
    }
    
    for algo, map_size_map in algorithms_row_map.items():
        for map_size, row_idx in map_size_map.items():
            values = []
            # 列C-H对应箱子数 3-8 (Column 3-8)
            for col_idx in range(3, 9):  # Columns C-H (numbers 3-8)
                cell = ws.cell(row=row_idx, column=col_idx)
                cell_value = cell.value
                # 处理特殊值
                if cell_value == 'timeout' or cell_value == 'nan' or cell_value is None:
                    values.append(None)
                else:
                    try:
                        values.append(float(cell_value))
                    except:
                        values.append(None)
            
            data[algo][map_size] = values
    
    return data, box_counts


def plot_graphs():
    """绘制3张图表，分别对应不同的地图大小"""
    data, box_counts = read_data_from_excel()
    
    # 3种地图大小
    map_sizes = [4, 5, 6]
    
    # 创建3个子图
    fig, axes = plt.subplots(1, 3, figsize=(16, 5))
    fig.suptitle('Search Algorithm Performance: Steps vs Box Count', fontsize=16, fontweight='bold')
    
    # 算法和颜色映射
    algorithms = ['DFS', 'BFS', 'IDS', 'A*', 'greedy']
    colors = ['#FF6B6B', '#4ECDC4', '#45B7D1', '#FFA07A', '#98D8C8']
    markers = ['o', 's', '^', 'D', 'v']
    
    for idx, map_size in enumerate(map_sizes):
        ax = axes[idx]
        
        # 绘制每个算法的曲线
        for algo_idx, algo in enumerate(algorithms):
            values = data[algo][map_size]
            
            # 只绘制非None的数据点
            valid_x = []
            valid_y = []
            for box_idx, val in enumerate(values):
                if val is not None:
                    valid_x.append(box_counts[box_idx])
                    valid_y.append(val)
            
            if valid_x:  # 如果有有效数据
                ax.plot(valid_x, valid_y, 
                       marker=markers[algo_idx],
                       linestyle='-',
                       linewidth=2,
                       markersize=8,
                       color=colors[algo_idx],
                       label=algo,
                       alpha=0.8)
        
        # 设置坐标轴和标签
        ax.set_xlabel('Box Count', fontsize=12, fontweight='bold')
        ax.set_ylabel('Steps Required', fontsize=12, fontweight='bold')
        ax.set_title('Map Size: {}x{}'.format(map_size, map_size), fontsize=13, fontweight='bold')
        
        # 设置x轴为整数
        ax.set_xticks([3, 4, 5, 6, 7, 8])
        ax.set_xticklabels([3, 4, 5, 6, 7, 8])
        
        # 网格
        ax.grid(True, alpha=0.3, linestyle='--')
        
        # 图例
        ax.legend(loc='best', fontsize=10, framealpha=0.9)
        
        # 设置背景色
        ax.set_facecolor('#f8f9fa')
    
    plt.tight_layout()
    
    # 保存图表
    output_path = r'd:\project\MULTI AGENT\data\algorithm_comparison.png'
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print('Graph saved to: ' + output_path)
    
    # 打印数据摘要
    print('\n' + '='*60)
    print('Data Summary')
    print('='*60)
    for map_size in map_sizes:
        print('\nMap Size: {}x{}'.format(map_size, map_size))
        print('-' * 60)
        for algo in algorithms:
            values = data[algo][map_size]
            valid_vals = [v for v in values if v is not None]
            valid_boxes = [box_counts[i] for i, v in enumerate(values) if v is not None]
            if valid_vals:
                print('  {}: boxes {} -> steps {}'.format(algo, valid_boxes, valid_vals))


if __name__ == "__main__":
    plot_graphs()
    print('\nDone!')


def plot_graphs():
    """绘制3张图表，分别对应不同的地图大小"""
    data, box_counts = read_data_from_excel()
    
    # 3种地图大小
    map_sizes = [4, 5, 6]
    
    # 创建3个子图
    fig, axes = plt.subplots(1, 3, figsize=(16, 5))
    fig.suptitle('搜索算法性能对比：解题所需步骤数 vs 箱子数量', fontsize=16, fontweight='bold')
    
    # 算法和颜色映射
    algorithms = ['DFS', 'BFS', 'IDS', 'A*', 'greedy']
    colors = ['#FF6B6B', '#4ECDC4', '#45B7D1', '#FFA07A', '#98D8C8']
    markers = ['o', 's', '^', 'D', 'v']
    
    for idx, map_size in enumerate(map_sizes):
        ax = axes[idx]
        
        # 绘制每个算法的曲线
        for algo_idx, algo in enumerate(algorithms):
            values = data[algo][map_size]
            
            # 只绘制非None的数据点
            valid_x = []
            valid_y = []
            for box_idx, val in enumerate(values):
                if val is not None:
                    valid_x.append(box_counts[box_idx])
                    valid_y.append(val)
            
            if valid_x:  # 如果有有效数据
                ax.plot(valid_x, valid_y, 
                       marker=markers[algo_idx],
                       linestyle='-',
                       linewidth=2,
                       markersize=8,
                       color=colors[algo_idx],
                       label=algo,
                       alpha=0.8)
        
        # 设置坐标轴和标签
        ax.set_xlabel('箱子数量', fontsize=12, fontweight='bold')
        ax.set_ylabel('解题所需步骤数', fontsize=12, fontweight='bold')
        ax.set_title(f'地图大小: {map_size}×{map_size}', fontsize=13, fontweight='bold')
        
        # 设置x轴为整数
        ax.set_xticks([3, 4, 5, 6, 7, 8])
        ax.set_xticklabels([3, 4, 5, 6, 7, 8])
        
        # 网格
        ax.grid(True, alpha=0.3, linestyle='--')
        
        # 图例
        ax.legend(loc='best', fontsize=10, framealpha=0.9)
        
        # 设置背景色
        ax.set_facecolor('#f8f9fa')
    
    plt.tight_layout()
    
    # 保存图表
    output_path = r'd:\project\MULTI AGENT\data\algorithm_comparison.png'
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"✅ 图表已保存到: {output_path}")
    
    # 显示图表
    plt.show()
    
    # 打印数据摘要
    print("\n" + "="*60)
    print("数据摘要")
    print("="*60)
    for map_size in map_sizes:
        print(f"\n地图大小: {map_size}×{map_size}")
        print("-" * 60)
        for algo in algorithms:
            values = data[algo][map_size]
            valid_vals = [v for v in values if v is not None]
            if valid_vals:
                print(f"  {algo:8s}: 箱子数 {[box_counts[i] for i, v in enumerate(values) if v is not None]} "
                      f"-> 步数 {valid_vals}")

if __name__ == "__main__":
    plot_graphs()
