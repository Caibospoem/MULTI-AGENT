import pygame
import sys
from collections import deque
import heapq
import time

# --- 1. 初始化和基本设置 ---
pygame.init()

# 游戏窗口设置
TILE_SIZE = 60
MAP_WIDTH = 6
MAP_HEIGHT = 6
SCREEN_WIDTH = MAP_WIDTH * TILE_SIZE
SCREEN_HEIGHT = MAP_HEIGHT * TILE_SIZE
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("多箱子位置互换解谜（含搜索智能体）")

# 颜色定义
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GRAY = (128, 128, 128)
RED = (255, 100, 100)      # 箱子A
GREEN = (100, 255, 100)    # 箱子B
BLUE = (100, 100, 255)     # 箱子C
YELLOW = (255, 255, 100)   # 玩家
ORANGE = (255, 180, 80)

# 游戏元素常量
EMPTY = 0
WALL = 1
BOX_A = 2
BOX_B = 3
BOX_C = 4
PLAYER = 5

# --- 2. 游戏地图定义 ---
Start_state = [
    [1,1,1,1,1,1],
    [1,0,0,0,0,1],
    [1,0,0,0,0,1],
    [1,0,0,0,0,1],
    [1,2,3,4,5,1],
    [1,1,1,1,1,1]
]

Goal_state = [
    [1,1,1,1,1,1],
    [1,0,0,0,0,1],
    [1,0,2,0,0,1],
    [1,0,3,0,0,1],
    [1,0,4,0,5,1],
    [1,1,1,1,1,1]
]

# 方便使用的移动定义
MOVES = {
    "UP": (0, -1),
    "DOWN": (0, 1),
    "LEFT": (-1, 0),
    "RIGHT": (1, 0)
}

# --- 3. 状态与搜索工具函数 ---
def state_to_tuple(grid):
    """把可变的列表地图转成不可变的 tuple of tuples（用于哈希/visited）"""
    return tuple(tuple(row) for row in grid)

def tuple_to_list(t):
    return [list(row) for row in t]

def find_player_in(grid):
    for y,row in enumerate(grid):
        for x,val in enumerate(row):
            if val == PLAYER:
                return (x,y)
    return None

def apply_move_to_state(state_tuple, move):
    """对给定状态（tuple of tuples）应用一个动作，返回新的state_tuple（如果合法），以及是否成功"""
    grid = tuple_to_list(state_tuple)
    dx, dy = MOVES[move]
    player_pos = find_player_in(grid)
    if not player_pos:
        return None
    x, y = player_pos
    nx, ny = x + dx, y + dy
    # 边界/墙检查
    if not (0 <= ny < len(grid) and 0 <= nx < len(grid[0])): return None
    if grid[ny][nx] == WALL: return None
    # 互换（玩家与目标元素互换）
    grid[y][x], grid[ny][nx] = grid[ny][nx], grid[y][x]
    return state_to_tuple(grid)

def is_goal(state_tuple, goal_tuple):
    return state_tuple == goal_tuple

def heuristic_boxes_manhattan(state_tuple, goal_tuple):
    """A* 启发函数：对每个箱子（2,3,4）使用曼哈顿距离求和到其目标位置"""
    grid = state_tuple
    goal = goal_tuple
    positions = {}
    goal_positions = {}
    H = 0
    for y,row in enumerate(grid):
        for x,val in enumerate(row):
            if val in (BOX_A,BOX_B,BOX_C):
                positions[val] = (x,y)
    for y,row in enumerate(goal):
        for x,val in enumerate(row):
            if val in (BOX_A,BOX_B,BOX_C):
                goal_positions[val] = (x,y)
    for box in (BOX_A,BOX_B,BOX_C):
        if box in positions and box in goal_positions:
            x1,y1 = positions[box]
            x2,y2 = goal_positions[box]
            H += abs(x1-x2) + abs(y1-y2)
    return H

# --- 4. 搜索算法实现（返回动作序列） ---
def bfs(start, goal):
    start_t = state_to_tuple(start)
    goal_t = state_to_tuple(goal)
    q = deque()
    q.append((start_t, []))
    visited = set([start_t])
    while q:
        state, path = q.popleft()
        if is_goal(state, goal_t):
            return path
        for m in MOVES:
            nxt = apply_move_to_state(state, m)
            if nxt and nxt not in visited:
                visited.add(nxt)
                q.append((nxt, path + [m]))
    return None

def dfs(start, goal, max_depth=1000):
    start_t = state_to_tuple(start)
    goal_t = state_to_tuple(goal)
    visited = set()
    found = None

    def _dfs(state, path, depth):
        nonlocal found
        if found is not None:
            return True
        if depth > max_depth:
            return False
        if state in visited:
            return False
        visited.add(state)
        if is_goal(state, goal_t):
            found = path.copy()
            return True
        for m in MOVES:
            nxt = apply_move_to_state(state, m)
            if nxt:
                if _dfs(nxt, path + [m], depth+1):
                    return True
        return False

    _dfs(start_t, [], 0)
    return found

def ids(start, goal, max_depth_limit=50):
    start_t = state_to_tuple(start)
    goal_t = state_to_tuple(goal)
    for depth_limit in range(0, max_depth_limit+1):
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
            visited.add(state)
            if is_goal(state, goal_t):
                found = path.copy()
                return True
            for m in MOVES:
                nxt = apply_move_to_state(state, m)
                if nxt:
                    if _dls(nxt, path + [m], depth+1):
                        return True
            return False
        _dls(start_t, [], 0)
        if found is not None:
            return found
    return None

def astar(start, goal):
    start_t = state_to_tuple(start)
    goal_t = state_to_tuple(goal)
    open_heap = []
    g_scores = {start_t: 0}
    f_start = heuristic_boxes_manhattan(start_t, goal_t)
    heapq.heappush(open_heap, (f_start, 0, start_t, []))  # (f, g, state, path)
    visited = set()
    while open_heap:
        f, g, state, path = heapq.heappop(open_heap)
        if state in visited:
            continue
        visited.add(state)
        if is_goal(state, goal_t):
            return path
        for m in MOVES:
            nxt = apply_move_to_state(state, m)
            if not nxt: continue
            tentative_g = g + 1
            if nxt in g_scores and tentative_g >= g_scores[nxt]:
                continue
            g_scores[nxt] = tentative_g
            h = heuristic_boxes_manhattan(nxt, goal_t)
            heapq.heappush(open_heap, (tentative_g + h, tentative_g, nxt, path + [m]))
    return None

# --- 5. 游戏核心逻辑类（保留并扩展） ---
class MultiBoxSwapGame:
    def __init__(self):
        self.current_map = [row[:] for row in Start_state]
        self.player_pos = self.find_player()
        self.moves = 0
        self.goal_map = Goal_state
        self.solution = None  # 存放最近一次搜索到的解（动作列表）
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
                if val >= 2 and val < 5:  # 2~19 表示箱子
                    if goal_val != val:
                        return False
        return True

    def reset(self):
        self.current_map = [row[:] for row in Start_state]
        self.player_pos = self.find_player()
        self.moves = 0
        self.solution = None
        self.solution_steps_done = 0

# --- 6. 绘制函数（增加求解信息显示） ---
def draw_game(screen, game):
    screen.fill(BLACK)
    for y, row in enumerate(game.current_map):
        for x, tile in enumerate(row):
            rect = pygame.Rect(x * TILE_SIZE, y * TILE_SIZE, TILE_SIZE, TILE_SIZE)
            if tile == WALL:
                pygame.draw.rect(screen, GRAY, rect)
            elif tile == EMPTY:
                pygame.draw.rect(screen, BLACK, rect)
            elif tile == BOX_A:
                pygame.draw.rect(screen, RED, rect)
                pygame.draw.rect(screen, WHITE, rect, 2)
                font = pygame.font.Font(None, 24)
                text = font.render("A", True, WHITE)
                screen.blit(text, (x * TILE_SIZE + 12, y * TILE_SIZE + 8))
            elif tile == BOX_B:
                pygame.draw.rect(screen, GREEN, rect)
                pygame.draw.rect(screen, WHITE, rect, 2)
                font = pygame.font.Font(None, 24)
                text = font.render("B", True, WHITE)
                screen.blit(text, (x * TILE_SIZE + 12, y * TILE_SIZE + 8))
            elif tile == BOX_C:
                pygame.draw.rect(screen, BLUE, rect)
                pygame.draw.rect(screen, WHITE, rect, 2)
                font = pygame.font.Font(None, 24)
                text = font.render("C", True, WHITE)
                screen.blit(text, (x * TILE_SIZE + 12, y * TILE_SIZE + 8))
            elif tile == PLAYER:
                pygame.draw.rect(screen, BLACK, rect)
                pygame.draw.circle(screen, YELLOW, 
                                 (x * TILE_SIZE + TILE_SIZE//2, 
                                  y * TILE_SIZE + TILE_SIZE//2), 
                                 TILE_SIZE//3)
    # 显示步数和提示
    font = pygame.font.Font(None, 24)
    text = font.render(f"Moves: {game.moves}", True, WHITE)
    screen.blit(text, (10, 10))
    info_lines = [
        "1: DFS    2: BFS    3: IDS    4: A*    a: Auto-play solution",
        "Arrow keys: manual move    r: reset"
    ]
    for i, line in enumerate(info_lines):
        s = font.render(line, True, ORANGE)
        screen.blit(s, (10, 40 + i*20))

    # 如果有解，显示解长度
    if game.solution is not None:
        s = font.render(f"Solution length: {len(game.solution)}    Progress: {game.solution_steps_done}/{len(game.solution)}", True, WHITE)
        screen.blit(s, (10, SCREEN_HEIGHT - 30))

    pygame.display.flip()

# --- 7. 主游戏循环（含调用搜索和自动播放） ---
def main():
    clock = pygame.time.Clock()
    game = MultiBoxSwapGame()
    running = True
    auto_play = False
    autoplay_delay = 0.2  # 每步自动回放间隔（秒）
    last_step_time = 0

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                # 手动移动或重置（与原版保持）
                if event.key == pygame.K_UP:
                    game.swap_with_element(0, -1)
                    auto_play = False
                elif event.key == pygame.K_DOWN:
                    game.swap_with_element(0, 1)
                    auto_play = False
                elif event.key == pygame.K_LEFT:
                    game.swap_with_element(-1, 0)
                    auto_play = False
                # elif event.key == pygame.K_RIGHT:
                    # game.swap_with_element(1, 0)
                    # auto_play = False
                elif event.key == pygame.K_r:
                    game.reset()
                    auto_play = False

                # 启动搜索（1/2/3/4）
                elif event.key == pygame.K_1:
                    print("Running DFS...")
                    start_map = [row[:] for row in game.current_map]
                    sol = dfs(start_map, game.goal_map, max_depth=200)  # 限深保护
                    game.solution = sol
                    game.solution_steps_done = 0
                    auto_play = False
                    print("DFS result:", "Found" if sol else "No solution", "len=", len(sol) if sol else "-")
                elif event.key == pygame.K_2:
                    print("Running BFS...")
                    start_map = [row[:] for row in game.current_map]
                    sol = bfs(start_map, game.goal_map)
                    game.solution = sol
                    game.solution_steps_done = 0
                    auto_play = False
                    print("BFS result:", "Found" if sol else "No solution", "len=", len(sol) if sol else "-")
                elif event.key == pygame.K_3:
                    print("Running IDS...")
                    start_map = [row[:] for row in game.current_map]
                    sol = ids(start_map, game.goal_map, max_depth_limit=30)
                    game.solution = sol
                    game.solution_steps_done = 0
                    auto_play = False
                    print("IDS result:", "Found" if sol else "No solution", "len=", len(sol) if sol else "-")
                elif event.key == pygame.K_4:
                    print("Running A*...")
                    start_map = [row[:] for row in game.current_map]
                    sol = astar(start_map, game.goal_map)
                    game.solution = sol
                    game.solution_steps_done = 0
                    auto_play = False
                    print("A* result:", "Found" if sol else "No solution", "len=", len(sol) if sol else "-")

                # 自动回放解
                elif event.key == pygame.K_RIGHT:
                    if game.solution:
                        auto_play = True
                        last_step_time = time.time()
                    else:
                        print("No solution available. Run an algorithm first.")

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
                    auto_play = False  # 播放完毕

        draw_game(screen, game)

        # 检查胜利条件（显示并重置）
        if game.check_win():
            font = pygame.font.Font(None, 72)
            text = font.render("YOU WIN!", True, WHITE)
            text_rect = text.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2))
            screen.blit(text, text_rect)
            pygame.display.flip()
            pygame.time.wait(1500)  # 胜利画面停留
            game.reset()

        clock.tick(60)

    pygame.quit()
    sys.exit()

# --- 启动游戏 ---
if __name__ == "__main__":
    main()
