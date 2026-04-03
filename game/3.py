import pygame
import sys
from collections import deque
import heapq
import time
import gc  # 添加垃圾回收

# --- 1. 初始化和基本设置 ---
pygame.init()

# 游戏窗口设置
TILE_SIZE = 60
MAP_WIDTH = 8
MAP_HEIGHT = 8
SCREEN_WIDTH = MAP_WIDTH * TILE_SIZE
SCREEN_HEIGHT = MAP_HEIGHT * TILE_SIZE
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("多箱子位置互换解谜（可切换 3~8 箱）")

# 颜色定义
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GRAY = (128, 128, 128)
YELLOW = (255, 255, 100)   # 玩家
ORANGE = (255, 180, 80)

# 给多箱子一个颜色池（循环使用）
BOX_COLORS = [
    (255, 100, 100),   # A
    (100, 255, 100),   # B
    (100, 100, 255),   # C
    (200, 150, 255),
    (255, 200, 100),
    (150, 255, 200),
    (255, 150, 200),
    (180, 180, 180),
]

# 游戏元素常量
EMPTY = 0
WALL = 1
BOX_START_VALUE = 2   # 第一个箱子的编号，从 2 开始，后续依次 +1
PLAYER = 20           # 玩家用一个不会和箱子冲突的高值

# 方便使用的移动定义
MOVES = {
    "UP": (0, -1),
    "DOWN": (0, 1),
    "LEFT": (-1, 0),
    "RIGHT": (1, 0)
}

# --- 2. 地图生成（支持 3~8 个箱子） ---
def generate_map(num_boxes=3):
    assert 3 <= num_boxes <= 8, "箱子数量必须在 3~8 之间"
    W, H = MAP_WIDTH, MAP_HEIGHT
    # 初始化空格
    grid = [[EMPTY for _ in range(W)] for _ in range(H)]
    # 墙壁
    for i in range(W):
        grid[0][i] = WALL
        grid[H-1][i] = WALL
    for j in range(H):
        grid[j][0] = WALL
        grid[j][W-1] = WALL

    # 可用的内部格子（从底部向上、从左到右填充）
    inner_positions = [(x, y) for y in range(H-2, 0, -1) for x in range(1, W-1)]
    # 放置箱子
    for i in range(num_boxes):
        x, y = inner_positions[i]
        grid[y][x] = BOX_START_VALUE + i
    # 玩家放在第 num_boxes 后的第一个可用格
    player_pos = inner_positions[num_boxes]
    grid[player_pos[1]][player_pos[0]] = PLAYER

    # 生成目标态：将箱子按列排列（从 x=2 开始，竖向填充），玩家放在一个未占用位置
    goal = [[EMPTY for _ in range(W)] for _ in range(H)]
    for i in range(W):
        goal[0][i] = WALL
        goal[H-1][i] = WALL
    for j in range(H):
        goal[j][0] = WALL
        goal[j][W-1] = WALL

    # 目标排列位置集合（列优先：列 x=2,3,1,4 的顺序，行从 1..H-2）
    target_cols = [2, 3, 1, 4]
    target_positions = []
    for x in target_cols:
        for y in range(1, H-1):
            target_positions.append((x, y))
    # 把箱子放到目标位置
    for i in range(num_boxes):
        tx, ty = target_positions[i]
        goal[ty][tx] = BOX_START_VALUE + i
    # 放置玩家（放到一个空的内部格子）
    for pos in inner_positions:
        if goal[pos[1]][pos[0]] == EMPTY:
            goal[pos[1]][pos[0]] = PLAYER
            break

    return grid, goal

# --- 3. 状态与搜索工具函数（复用并适配多箱） ---
def state_to_tuple(grid):
    """Convert grid to tuple - optimized for memory"""
    return tuple(tuple(row) for row in grid)

def tuple_to_list(t):
    return [list(row) for row in t]

def find_player_in(grid):
    for y, row in enumerate(grid):
        for x, val in enumerate(row):
            if val == PLAYER:
                return (x, y)
    return None

def compress_state(grid):
    """
    Compress state into a more memory-efficient format.
    Store only positions of boxes and player, not the entire grid.
    """
    boxes = {}  # {box_id: (x, y)}
    player_pos = None
    for y, row in enumerate(grid):
        for x, val in enumerate(row):
            if BOX_START_VALUE <= val < PLAYER:
                boxes[val] = (x, y)
            elif val == PLAYER:
                player_pos = (x, y)
    return (frozenset(boxes.items()), player_pos)

def decompress_state(compressed, grid_template):
    """Reconstruct grid from compressed state using template"""
    boxes_items, player_pos = compressed
    grid = [row[:] for row in grid_template]
    # 清空所有非墙格子
    for y, row in enumerate(grid):
        for x in range(len(row)):
            if grid[y][x] != WALL:
                grid[y][x] = EMPTY
    # 放置箱子和玩家
    for box_id, (x, y) in boxes_items:
        grid[y][x] = box_id
    if player_pos:
        grid[player_pos[1]][player_pos[0]] = PLAYER
    return grid

def apply_move_to_state(state_tuple, move):
    """Apply move to compressed state"""
    grid = tuple_to_list(state_tuple)
    dx, dy = MOVES[move]
    player_pos = find_player_in(grid)
    if not player_pos:
        return None
    x, y = player_pos
    nx, ny = x + dx, y + dy
    # 边界/墙检查
    if not (0 <= ny < len(grid) and 0 <= nx < len(grid[0])):
        return None
    if grid[ny][nx] == WALL:
        return None
    # 互换（玩家与目标元素互换）
    grid[y][x], grid[ny][nx] = grid[ny][nx], grid[y][x]
    return state_to_tuple(grid)

def is_goal(state_tuple, goal_tuple):
    return state_tuple == goal_tuple

# 启发函数：把所有编号在 BOX_START_VALUE..PLAYER-1 的当作箱子
def heuristic_boxes_manhattan(state_tuple, goal_tuple):
    grid = state_tuple
    goal = goal_tuple
    positions = {}
    goal_positions = {}
    H = 0
    for y, row in enumerate(grid):
        for x, val in enumerate(row):
            if BOX_START_VALUE <= val < PLAYER:
                positions[val] = (x, y)
    for y, row in enumerate(goal):
        for x, val in enumerate(row):
            if BOX_START_VALUE <= val < PLAYER:
                goal_positions[val] = (x, y)
    for box, p1 in positions.items():
        if box in goal_positions:
            p2 = goal_positions[box]
            H += abs(p1[0] - p2[0]) + abs(p1[1] - p2[1])
    return H

# --- 4. 搜索算法（和之前一致） ---
def bfs(start, goal, max_states=50000):
    """BFS with memory limit to prevent memory overflow"""
    start_t = state_to_tuple(start)
    goal_t = state_to_tuple(goal)
    q = deque()
    q.append((start_t, []))
    visited = set([start_t])
    states_explored = 0
    
    while q:
        if len(visited) > max_states:
            print(f"Warning: BFS exceeded max_states limit ({max_states}). Stopping search.")
            visited.clear()
            gc.collect()
            return None
        
        state, path = q.popleft()
        states_explored += 1
        
        if is_goal(state, goal_t):
            print(f"BFS: Found solution in {states_explored} states, path length: {len(path)}")
            return path
        
        for m in MOVES:
            nxt = apply_move_to_state(state, m)
            if nxt and nxt not in visited:
                visited.add(nxt)
                q.append((nxt, path + [m]))
        
        # 定期垃圾回收
        if states_explored % 5000 == 0:
            gc.collect()
    
    print(f"BFS: No solution found after {states_explored} states")
    visited.clear()
    gc.collect()
    return None


def dfs(start, goal, max_depth=1000, max_states=50000):
    """DFS with memory limit"""
    start_t = state_to_tuple(start)
    goal_t = state_to_tuple(goal)
    visited = set()
    found = None
    states_count = [0]  # 用列表作为可变计数器

    def _dfs(state, path, depth):
        nonlocal found
        if found is not None:
            return True
        if depth > max_depth:
            return False
        if state in visited:
            return False
        
        # 检查内存限制
        states_count[0] += 1
        if states_count[0] > max_states:
            print(f"Warning: DFS exceeded max_states limit ({max_states}). Stopping search.")
            found = None
            return False
        
        visited.add(state)
        if is_goal(state, goal_t):
            found = path.copy()
            return True
        for m in MOVES:
            nxt = apply_move_to_state(state, m)
            if nxt:
                if _dfs(nxt, path + [m], depth + 1):
                    return True
        return False

    _dfs(start_t, [], 0)
    print(f"DFS: Explored {states_count[0]} states, visited set size: {len(visited)}")
    return found


def ids(start, goal, max_depth_limit=50, max_states=50000):
    """Iterative Deepening Search with memory limit"""
    start_t = state_to_tuple(start)
    goal_t = state_to_tuple(goal)
    total_states = [0]  # 总状态计数
    
    for depth_limit in range(0, max_depth_limit + 1):
        visited = set()
        found = None
        
        def _dls(state, path, depth):
            nonlocal found
            if found is not None:
                return True
            if depth > depth_limit:
                return False
            if state in visited:
                return False
            
            total_states[0] += 1
            if total_states[0] > max_states:
                print(f"Warning: IDS exceeded max_states limit ({max_states}). Stopping search.")
                return False
            
            visited.add(state)
            if is_goal(state, goal_t):
                found = path.copy()
                return True
            for m in MOVES:
                nxt = apply_move_to_state(state, m)
                if nxt:
                    if _dls(nxt, path + [m], depth + 1):
                        return True
            return False

        _dls(start_t, [], 0)
        if found is not None:
            print(f"IDS: Found at depth {depth_limit}, total states explored: {total_states[0]}")
            return found
    
    print(f"IDS: No solution found, total states explored: {total_states[0]}")
    return None


def astar(start, goal, max_states=50000):
    """A* search with memory limit"""
    start_t = state_to_tuple(start)
    goal_t = state_to_tuple(goal)
    open_heap = []
    g_scores = {start_t: 0}
    f_start = heuristic_boxes_manhattan(start_t, goal_t)
    heapq.heappush(open_heap, (f_start, 0, start_t, []))  # (f, g, state, path)
    visited = set()
    states_explored = 0
    
    while open_heap:
        if len(visited) > max_states or len(g_scores) > max_states:
            print(f"Warning: A* exceeded max_states limit ({max_states}). Stopping search.")
            return None
        
        f, g, state, path = heapq.heappop(open_heap)
        if state in visited:
            continue
        visited.add(state)
        states_explored += 1
        
        if is_goal(state, goal_t):
            print(f"A*: Found solution, states explored: {states_explored}, visited: {len(visited)}")
            return path
        
        for m in MOVES:
            nxt = apply_move_to_state(state, m)
            if not nxt:
                continue
            tentative_g = g + 1
            if nxt in g_scores and tentative_g >= g_scores[nxt]:
                continue
            g_scores[nxt] = tentative_g
            h = heuristic_boxes_manhattan(nxt, goal_t)
            heapq.heappush(open_heap, (tentative_g + h, tentative_g, nxt, path + [m]))
    
    print(f"A*: No solution found, states explored: {states_explored}, visited: {len(visited)}")
    return None

def greedy_best_first(start, goal, max_states=100000):
    """Greedy Best-First Search - uses only heuristic, more memory efficient"""
    start_t = state_to_tuple(start)
    goal_t = state_to_tuple(goal)
    open_heap = []
    h_start = heuristic_boxes_manhattan(start_t, goal_t)
    heapq.heappush(open_heap, (h_start, start_t, []))  # (h, state, path)
    visited = set()
    states_explored = 0
    
    while open_heap:
        if len(visited) > max_states:
            print(f"Warning: Greedy BFS exceeded max_states limit ({max_states}). Stopping search.")
            return None
        
        h, state, path = heapq.heappop(open_heap)
        
        if state in visited:
            continue
        visited.add(state)
        states_explored += 1
        
        if is_goal(state, goal_t):
            print(f"Greedy BFS: Found solution, states explored: {states_explored}, path length: {len(path)}")
            return path
        
        for m in MOVES:
            nxt = apply_move_to_state(state, m)
            if nxt and nxt not in visited:
                h_nxt = heuristic_boxes_manhattan(nxt, goal_t)
                heapq.heappush(open_heap, (h_nxt, nxt, path + [m]))
    
    print(f"Greedy BFS: No solution found, states explored: {states_explored}")
    return None

# --- 5. 游戏核心类 ---
class MultiBoxSwapGame:
    def __init__(self, start_map, goal_map):
        self.current_map = [row[:] for row in start_map]
        self.player_pos = self.find_player()
        self.moves = 0
        self.goal_map = goal_map
        self.solution = None
        self.solution_steps_done = 0

    def find_player(self):
        for y, row in enumerate(self.current_map):
            for x, tile in enumerate(row):
                if tile == PLAYER:
                    return [x, y]
        return [0, 0]

    def swap_with_element(self, dx, dy):
        new_x = self.player_pos[0] + dx
        new_y = self.player_pos[1] + dy
        if not (0 <= new_y < len(self.current_map) and 0 <= new_x < len(self.current_map[0])):
            return False
        if self.current_map[new_y][new_x] == WALL:
            return False
        # 互换
        target_element = self.current_map[new_y][new_x]
        self.current_map[self.player_pos[1]][self.player_pos[0]] = target_element
        self.player_pos = [new_x, new_y]
        self.current_map[new_y][new_x] = PLAYER
        self.moves += 1
        return True

    def apply_move_name(self, move_name):
        dx, dy = MOVES[move_name]
        return self.swap_with_element(dx, dy)

    # def check_win(self):
    #     for y in range(len(self.current_map)):
    #         for x in range(len(self.current_map[0])):
    #             if self.current_map[y][x] != self.goal_map[y][x]:
    #                 return False
    #     return True
    def check_win(self):
        for y in range(len(self.current_map)):
            for x in range(len(self.current_map[0])):
                val = self.current_map[y][x]
                goal_val = self.goal_map[y][x]
                # 只检查箱子是否在目标位置，忽略玩家位置
                if val >= 2 and val < 10:  # 2~9 表示箱子
                    if goal_val != val:
                        return False
        return True

    def reset(self, start_map=None, goal_map=None):
        if start_map is not None:
            self.current_map = [row[:] for row in start_map]
            self.goal_map = goal_map
        else:
            self.current_map = [row[:] for row in self.current_map]
        self.player_pos = self.find_player()
        self.moves = 0
        self.solution = None
        self.solution_steps_done = 0

# --- 6. 绘制函数 ---
font_small = pygame.font.Font(None, 24)
font_big = pygame.font.Font(None, 72)

def draw_game(screen, game, num_boxes):
    screen.fill(BLACK)
    for y, row in enumerate(game.current_map):
        for x, tile in enumerate(row):
            rect = pygame.Rect(x * TILE_SIZE, y * TILE_SIZE, TILE_SIZE, TILE_SIZE)
            if tile == WALL:
                pygame.draw.rect(screen, GRAY, rect)
            elif tile == EMPTY:
                pygame.draw.rect(screen, BLACK, rect)
            elif tile == PLAYER:
                pygame.draw.rect(screen, BLACK, rect)
                pygame.draw.circle(screen, YELLOW, (x * TILE_SIZE + TILE_SIZE // 2, y * TILE_SIZE + TILE_SIZE // 2), TILE_SIZE // 3)
            elif tile >= BOX_START_VALUE and tile < PLAYER:
                idx = tile - BOX_START_VALUE
                color = BOX_COLORS[idx % len(BOX_COLORS)]
                pygame.draw.rect(screen, color, rect)
                pygame.draw.rect(screen, WHITE, rect, 2)
                label = chr(ord('A') + (idx % 26))
                text = font_small.render(label, True, WHITE)
                screen.blit(text, (x * TILE_SIZE + 12, y * TILE_SIZE + 8))

    # UI 文本
    text = font_small.render(f"Moves: {game.moves}", True, WHITE)
    screen.blit(text, (10, 10))
    info_lines = [
        "1: DFS    2: BFS    3: IDS    4: A*    g: Greedy    a: Auto-play",
        "Arrow keys: manual move    r: reset    3-8: 生成不同箱子数量"
    ]
    for i, line in enumerate(info_lines):
        s = font_small.render(line, True, ORANGE)
        screen.blit(s, (10, 40 + i * 20))

    if game.solution is not None:
        s = font_small.render(f"Solution length: {len(game.solution)}    Progress: {game.solution_steps_done}/{len(game.solution)}", True, WHITE)
        screen.blit(s, (10, SCREEN_HEIGHT - 30))

    # 显示当前箱子数量
    s2 = font_small.render(f"Boxes: {num_boxes}", True, WHITE)
    screen.blit(s2, (SCREEN_WIDTH - 120, 10))

    pygame.display.flip()

# --- 7. 主循环 ---
def main():
    clock = pygame.time.Clock()
    num_boxes = 3
    start_map, goal_map = generate_map(num_boxes=num_boxes)
    game = MultiBoxSwapGame(start_map, goal_map)
    running = True
    auto_play = False
    autoplay_delay = 0.2
    last_step_time = 0

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                # 自动回放控制
                if event.key == pygame.K_1:
                    if game.solution and not auto_play:
                        auto_play = True
                        last_step_time = time.time()
                    else:
                        game.swap_with_element(1, 0)
                        auto_play = False
                elif event.key == pygame.K_SPACE:
                    game.reset(start_map, goal_map)
                    auto_play = False

                # 启动搜索
                elif event.key == pygame.K_UP:
                    print("Running DFS...")
                    smap = [row[:] for row in game.current_map]
                    sol = dfs(smap, game.goal_map, max_depth=400, max_states=50000)
                    game.solution = sol
                    game.solution_steps_done = 0
                    auto_play = False
                    print("DFS result:", "Found" if sol else "No solution", "len=", len(sol) if sol else "-")
                elif event.key == pygame.K_DOWN:
                    print("Running BFS...")
                    smap = [row[:] for row in game.current_map]
                    sol = bfs(smap, game.goal_map, max_states=50000)
                    game.solution = sol
                    game.solution_steps_done = 0
                    auto_play = False
                    print("BFS result:", "Found" if sol else "No solution", "len=", len(sol) if sol else "-")
                elif event.key == pygame.K_LEFT:
                    print("Running IDS...")
                    smap = [row[:] for row in game.current_map]
                    sol = ids(smap, game.goal_map, max_depth_limit=60, max_states=50000)
                    game.solution = sol
                    game.solution_steps_done = 0
                    auto_play = False
                    print("IDS result:", "Found" if sol else "No solution", "len=", len(sol) if sol else "-")
                elif event.key == pygame.K_RIGHT:
                    print("Running A*...")
                    smap = [row[:] for row in game.current_map]
                    sol = astar(smap, game.goal_map, max_states=100000)
                    game.solution = sol
                    game.solution_steps_done = 0
                    auto_play = False
                    print("A* result:", "Found" if sol else "No solution", "len=", len(sol) if sol else "-")
                elif event.key == pygame.K_2:
                    print("Running Greedy Best-First Search...")
                    smap = [row[:] for row in game.current_map]
                    sol = greedy_best_first(smap, game.goal_map, max_states=100000)
                    game.solution = sol
                    game.solution_steps_done = 0
                    auto_play = False
                    print("Greedy result:", "Found" if sol else "No solution", "len=", len(sol) if sol else "-")

                # 切换箱子数量（键 3..8）
                elif event.key in [pygame.K_3, pygame.K_4, pygame.K_5, pygame.K_6, pygame.K_7, pygame.K_8]:
                    # 注意：这里使用数字键 3..8 来直接选择箱子数量
                    num_boxes = (event.key - pygame.K_0)
                    print(f"Generating map with {num_boxes} boxes...")
                    start_map, goal_map = generate_map(num_boxes=num_boxes)
                    game.reset(start_map, goal_map)
                    auto_play = False

        # 自动回放逻辑
        if auto_play and game.solution:
            now = time.time()
            if now - last_step_time >= autoplay_delay:
                if game.solution_steps_done < len(game.solution):
                    move_name = game.solution[game.solution_steps_done]
                    success = game.apply_move_name(move_name)
                    game.solution_steps_done += 1
                    last_step_time = now
                else:
                    auto_play = False

        draw_game(screen, game, num_boxes)

        # 胜利检测
        if game.check_win():
            text = font_big.render("YOU WIN!", True, WHITE)
            text_rect = text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
            screen.blit(text, text_rect)
            pygame.display.flip()
            pygame.time.wait(1200)
            start_map, goal_map = generate_map(num_boxes=num_boxes)
            game.reset(start_map, goal_map)

        clock.tick(60)

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()
