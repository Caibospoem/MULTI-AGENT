import pygame
# -----------------------------------
# 常量与配置
# -----------------------------------
TILE_SIZE = 60
MAP_WIDTH = 8
MAP_HEIGHT = 8


EMPTY = 0
WALL = 1
BOX_START_VALUE = 2
PLAYER = 20


MOVES = {
    'UP': (0, -1),
    'DOWN': (0, 1),
    'LEFT': (-1, 0),
    'RIGHT': (1, 0),
}


BOX_COLORS = [
    (255, 100, 100),
    (100, 255, 100),
    (100, 100, 255),
    (200, 150, 255),
    (255, 200, 100),
    (150, 255, 200),
    (255, 150, 200),
    (180, 180, 180),
]


# -----------------------------------
# 地图与状态表示
# -----------------------------------

def generate_map(num_boxes=3, width=MAP_WIDTH, height=MAP_HEIGHT):
    """生成初始 grid 和目标 grid（返回 grid, goal_grid）


    Map uses WALL border. Boxes numbered BOX_START_VALUE.. and player at PLAYER value.
    """
    assert 3 <= num_boxes <= 8
    W, H = width, height
    grid = [[EMPTY for _ in range(W)] for _ in range(H)]
    # walls
    for x in range(W):
        grid[0][x] = WALL
        grid[H-1][x] = WALL
    for y in range(H):
        grid[y][0] = WALL
        grid[y][W-1] = WALL


    inner_positions = [(x, y) for y in range(H-2, 0, -1) for x in range(1, W-1)]
    for i in range(num_boxes):
        x, y = inner_positions[i]
        grid[y][x] = BOX_START_VALUE + i
        px, py = inner_positions[num_boxes]
        grid[py][px] = PLAYER


    # goal: place boxes in target columns as in your design
    goal = [[EMPTY for _ in range(W)] for _ in range(H)]
    for x in range(W):
        goal[0][x] = WALL
        goal[H-1][x] = WALL
    for y in range(H):
        goal[y][0] = WALL
        goal[y][W-1] = WALL


    target_cols = [2, 3, 1, 4]
    target_positions = []
    for x in target_cols:
        for y in range(1, H-1):
            target_positions.append((x, y))
    for i in range(num_boxes):
        tx, ty = target_positions[i]
        goal[ty][tx] = BOX_START_VALUE + i
    # put player somewhere empty
    for pos in inner_positions:
        if goal[pos[1]][pos[0]] == EMPTY:
            goal[pos[1]][pos[0]] = PLAYER
            break
    return grid, goal

def grid_to_state(grid):
    """把 grid 压缩为 (player_pos, boxes_tuple)


    boxes_tuple: tuple of (box_id, x, y) sorted by box_id
    player_pos: (x,y)
    """
    boxes = []
    player = None
    H = len(grid)
    W = len(grid[0])
    for y in range(H):
        for x in range(W):
            v = grid[y][x]
            if v == PLAYER:
                player = (x, y)
            elif v >= BOX_START_VALUE and v < PLAYER:
                boxes.append((v, x, y))
                boxes.sort() # sort by id
                boxes_tuple = tuple(boxes)
    return (player, boxes_tuple)

def state_to_grid(state, width=MAP_WIDTH, height=MAP_HEIGHT):
    W, H = width, height
    grid = [[EMPTY for _ in range(W)] for _ in range(H)]
    for x in range(W):
        grid[0][x] = WALL
        grid[H-1][x] = WALL
    for y in range(H):
        grid[y][0] = WALL
        grid[y][W-1] = WALL
    player, boxes = state
    for bid, x, y in boxes:
        grid[y][x] = bid
    if player:
        px, py = player
        grid[py][px] = PLAYER
    return grid

def state_hashable(state):
    """返回一个可哈希的表示，用于 visited 集合。
    我们只把玩家位置 + 按 id 排序的箱子位置编码为元组
    """
    player, boxes = state
    return (player, boxes)

def is_goal_state(state, goal_state):
    """只比较箱子位置，不比较玩家位置"""
    _, boxes = state
    _, goal_boxes = goal_state
    # compare by box id -> positions
    goal_map = {bid: (x, y) for (bid, x, y) in goal_boxes}
    for (bid, x, y) in boxes:
        if bid not in goal_map:
            return False
        if goal_map[bid] != (x, y):
            return False
    return True

# -----------------------------------
# 邻居生成器
# -----------------------------------


def neighbors(state, grid_w=MAP_WIDTH, grid_h=MAP_HEIGHT):
    """返回列表 (next_state, move_name)


    逻辑：玩家可以与上下左右的格子互换（空格或箱子都可以互换），与原有 pygame 行为一致。
    """
    player, boxes = state
    px, py = player
    box_pos_map = { (x,y): bid for (bid,x,y) in boxes }
    box_id_map = { bid: (x,y) for (bid,x,y) in boxes }
    results = []
    for mname, (dx, dy) in MOVES.items():
        nx, ny = px + dx, py + dy
        # bounds and walls
        if not (0 <= nx < grid_w and 0 <= ny < grid_h):
            continue
        # walls
        if nx == 0 or nx == grid_w-1 or ny == 0 or ny == grid_h-1:
            continue
        # swap
        if (nx, ny) in box_pos_map:
            bid = box_pos_map[(nx, ny)]
            # move player to (nx,ny) and box to old player pos
            new_boxes = []
            for (b, x, y) in boxes:
                if b == bid:
                    new_boxes.append((b, px, py))
                else:
                    new_boxes.append((b, x, y))
                    new_boxes.sort()
                    new_state = ((nx, ny), tuple(new_boxes))
                    results.append((new_state, mname))
        else:
            # empty cell
            new_state = ((nx, ny), boxes)
            results.append((new_state, mname))
    return results

# -----------------------------------
# 简单 pygame 可视化（如果直接运行此模块）
# -----------------------------------


def run_pygame(num_boxes=3):
    pygame.init()
    screen = pygame.display.set_mode((TILE_SIZE * MAP_WIDTH, TILE_SIZE * MAP_HEIGHT))
    pygame.display.set_caption('Multi Box Swap - Play')
    start_grid, goal_grid = generate_map(num_boxes=num_boxes)
    start_state = grid_to_state(start_grid)
    goal_state = grid_to_state(goal_grid)


    clock = pygame.time.Clock()
    state = start_state
    running = True
    font = pygame.font.Font(None, 24)


    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_UP:
                    for ns, m in neighbors(state):
                        if m == 'UP':
                            state = ns
                            break
                elif event.key == pygame.K_DOWN:
                    for ns, m in neighbors(state):
                        if m == 'DOWN':
                            state = ns
                            break
                elif event.key == pygame.K_LEFT:
                    for ns, m in neighbors(state):
                        if m == 'LEFT':
                            state = ns
                            break
                elif event.key == pygame.K_RIGHT:
                    for ns, m in neighbors(state):
                        if m == 'RIGHT':
                            state = ns
                            break
                elif event.key == pygame.K_r:
                    start_grid, goal_grid = generate_map(num_boxes=num_boxes)
                    state = grid_to_state(start_grid)


        # draw
        screen.fill((0,0,0))
        grid = state_to_grid(state)
        for y, row in enumerate(grid):
            for x, v in enumerate(row):
                rect = pygame.Rect(x*TILE_SIZE, y*TILE_SIZE, TILE_SIZE, TILE_SIZE)
                if v == WALL:
                    pygame.draw.rect(screen, (128,128,128), rect)
                elif v == EMPTY:
                    pygame.draw.rect(screen, (0,0,0), rect)
                elif v == PLAYER:
                    pygame.draw.circle(screen, (255,255,100), (x*TILE_SIZE + TILE_SIZE//2, y*TILE_SIZE + TILE_SIZE//2), TILE_SIZE//3)
                elif v >= BOX_START_VALUE and v < PLAYER:
                    idx = v - BOX_START_VALUE
                    color = BOX_COLORS[idx % len(BOX_COLORS)]
                    pygame.draw.rect(screen, color, rect)
                    pygame.draw.rect(screen, (255,255,255), rect, 2)
                    label = chr(ord('A')+idx)
                    txt = font.render(label, True, (255,255,255))
                    screen.blit(txt, (x*TILE_SIZE + 8, y*TILE_SIZE + 4))
        pygame.display.flip()
        clock.tick(30)


    pygame.quit()




if __name__ == '__main__':
    run_pygame(3)