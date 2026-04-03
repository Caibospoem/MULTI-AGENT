import pygame
import sys

# --- 1. 初始化和基本设置 ---
pygame.init()

# 游戏窗口设置
TILE_SIZE = 60
MAP_WIDTH = 6
MAP_HEIGHT = 6
SCREEN_WIDTH = MAP_WIDTH * TILE_SIZE
SCREEN_HEIGHT = MAP_HEIGHT * TILE_SIZE
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("多箱子位置互换解谜")

# 颜色定义
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GRAY = (128, 128, 128)
RED = (255, 100, 100)      # 箱子A
GREEN = (100, 255, 100)    # 箱子B
BLUE = (100, 100, 255)     # 箱子C
YELLOW = (255, 255, 100)   # 玩家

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

# --- 3. 游戏核心逻辑类 ---
class MultiBoxSwapGame:
    def __init__(self):
        self.current_map = [row[:] for row in Start_state]
        self.player_pos = self.find_player()
        self.moves = 0
        self.goal_map = Goal_state

    def find_player(self):
        """在地图上找到玩家的初始位置"""
        for y, row in enumerate(self.current_map):
            for x, tile in enumerate(row):
                if tile == PLAYER:
                    return [x, y]
        return [0, 0]

    def swap_with_element(self, dx, dy):
        """处理玩家与目标位置元素的互换"""
        new_x = self.player_pos[0] + dx
        new_y = self.player_pos[1] + dy

        # 检查边界和墙
        if not (0 <= new_y < len(self.current_map) and 0 <= new_x < len(self.current_map[0])):
            return False
        if self.current_map[new_y][new_x] == WALL:
            return False

        # --- 核心互换逻辑 ---
        # 1. 获取目标位置的元素
        target_element = self.current_map[new_y][new_x]

        # 2. 将目标位置的元素放到玩家当前位置
        self.current_map[self.player_pos[1]][self.player_pos[0]] = target_element

        # 3. 将玩家移动到目标位置
        self.player_pos = [new_x, new_y]
        self.current_map[new_y][new_x] = PLAYER
        
        self.moves += 1
        return True

    # def check_win(self):
    #     """检查当前地图是否与目标地图一致"""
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

# --- 4. 绘制函数 ---
def draw_game(screen, game):
    """根据游戏状态绘制整个游戏画面"""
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
    
    # 显示步数
    font = pygame.font.Font(None, 36)
    text = font.render(f"Moves: {game.moves}", True, WHITE)
    screen.blit(text, (10, 10))
    
    pygame.display.flip()

# --- 5. 主游戏循环 ---
def main():
    clock = pygame.time.Clock()
    game = MultiBoxSwapGame()
    running = True
    
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_UP:
                    game.swap_with_element(0, -1)
                elif event.key == pygame.K_DOWN:
                    game.swap_with_element(0, 1)
                elif event.key == pygame.K_LEFT:
                    game.swap_with_element(-1, 0)
                elif event.key == pygame.K_RIGHT:
                    game.swap_with_element(1, 0)
                elif event.key == pygame.K_r:  # R键重置游戏
                    game = MultiBoxSwapGame()
        
        draw_game(screen, game)
        
        # 检查胜利条件
        if game.check_win():
            font = pygame.font.Font(None, 72)
            text = font.render("YOU WIN!", True, WHITE)
            text_rect = text.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2))
            screen.blit(text, text_rect)
            pygame.display.flip()
            pygame.time.wait(2000)  # 胜利画面停留2秒
            game = MultiBoxSwapGame() # 重新开始
        
        clock.tick(60) # 控制帧率
    
    pygame.quit()
    sys.exit()

# --- 启动游戏 ---
if __name__ == "__main__":
    main()
