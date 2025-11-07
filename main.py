# puyo_64/main.py
import pygame
import sys
import random

WIDTH, HEIGHT = 520, 560
CELL = 40
COLS, ROWS = 6, 12
BOARD_X, BOARD_Y = 20, 40
FPS = 60
CLEAR_WAIT_FRAMES = 25

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Puyo Style Falling Game")
clock = pygame.time.Clock()
font = pygame.font.SysFont("arial", 20)

COLOR_TABLE = {
    "red":   (210, 60, 60),
    "green": (70, 180, 90),
    "blue":  (70, 100, 210),
    "yellow":(230, 200, 70),
}
COLOR_KEYS = list(COLOR_TABLE.keys())

board = [[None for _ in range(ROWS)] for _ in range(COLS)]


class FallingPair:
    def __init__(self, col, row, colors):
        self.ax = col
        self.ay = row
        self.child_dx = 0
        self.child_dy = -1
        self.colors = colors

    def cells(self):
        return [
            (self.ax, self.ay, self.colors[0]),
            (self.ax + self.child_dx, self.ay + self.child_dy, self.colors[1])
        ]

    def rotate(self, board):
        ndx, ndy = -self.child_dy, self.child_dx
        new_child_col = self.ax + ndx
        new_child_row = self.ay + ndy
        if can_put_cell(new_child_col, new_child_row, board):
            self.child_dx, self.child_dy = ndx, ndy

    def move(self, dx, dy, board):
        new_ax = self.ax + dx
        new_ay = self.ay + dy
        new_cx = new_ax + self.child_dx
        new_cy = new_ay + self.child_dy
        if can_put_cell(new_ax, new_ay, board) and can_put_cell(new_cx, new_cy, board):
            self.ax = new_ax
            self.ay = new_ay
            return True
        return False


def can_put_cell(col, row, board):
    if col < 0 or col >= COLS or row >= ROWS:
        return False
    if row < 0:
        return True
    return board[col][row] is None


def create_new_pair():
    c1 = random.choice(COLOR_KEYS)
    c2 = random.choice(COLOR_KEYS)
    return FallingPair(2, 0, [c1, c2])


def lock_pair_to_board(pair, board):
    for col, row, color in pair.cells():
        if 0 <= col < COLS and 0 <= row < ROWS:
            board[col][row] = color


def find_groups(board):
    visited = [[False for _ in range(ROWS)] for _ in range(COLS)]
    groups = []
    for x in range(COLS):
        for y in range(ROWS):
            if board[x][y] is not None and not visited[x][y]:
                color = board[x][y]
                stack = [(x, y)]
                group = []
                visited[x][y] = True
                while stack:
                    cx, cy = stack.pop()
                    group.append((cx, cy))
                    for dx, dy in [(1,0),(-1,0),(0,1),(0,-1)]:
                        nx, ny = cx + dx, cy + dy
                        if 0 <= nx < COLS and 0 <= ny < ROWS:
                            if not visited[nx][ny] and board[nx][ny] == color:
                                visited[nx][ny] = True
                                stack.append((nx, ny))
                if len(group) >= 4:
                    groups.append(group)
    return groups


def apply_gravity(board):
    for x in range(COLS):
        stack = []
        for y in range(ROWS - 1, -1, -1):
            if board[x][y] is not None:
                stack.append(board[x][y])
        for y in range(ROWS - 1, -1, -1):
            if stack:
                board[x][y] = stack.pop(0)
            else:
                board[x][y] = None


def is_game_over(board):
    for x in range(COLS):
        if board[x][0] is not None:
            return True
    return False


def draw_background(surface):
    top = (190, 225, 245)
    bottom = (140, 195, 235)
    for i in range(HEIGHT):
        t = i / HEIGHT
        r = int(top[0] * (1 - t) + bottom[0] * t)
        g = int(top[1] * (1 - t) + bottom[1] * t)
        b = int(top[2] * (1 - t) + bottom[2] * t)
        pygame.draw.line(surface, (r, g, b), (0, i), (WIDTH, i))


def draw_board(surface, board, current_pair, highlight_cells=None):
    pygame.draw.rect(surface, (220, 220, 230),
                     (BOARD_X - 4, BOARD_Y - 4, COLS * CELL + 8, ROWS * CELL + 8),
                     border_radius=10)
    pygame.draw.rect(surface, (35, 35, 45),
                     (BOARD_X, BOARD_Y, COLS * CELL, ROWS * CELL))

    highlight_set = set(highlight_cells) if highlight_cells else set()

    # 固定分
    for x in range(COLS):
        for y in range(ROWS):
            color = board[x][y]
            if color is not None:
                if (x, y) in highlight_set:
                    draw_puyo(surface, x, y, COLOR_TABLE[color], flashing=True)
                else:
                    draw_puyo(surface, x, y, COLOR_TABLE[color])

    # 落下中（消去演出のときは表示しない）
    if current_pair is not None and not highlight_set:
        for col, row, color_key in current_pair.cells():
            if row >= 0:
                draw_puyo(surface, col, row, COLOR_TABLE[color_key])


def draw_puyo(surface, col, row, base_color, flashing=False):
    x = BOARD_X + col * CELL + CELL // 2
    y = BOARD_Y + row * CELL + CELL // 2
    radius = CELL // 2 - 1
    if flashing:
        pygame.draw.circle(surface, (255, 255, 255), (x, y), radius)
        pygame.draw.circle(surface, base_color, (x, y), radius - 4)
    else:
        pygame.draw.circle(surface, base_color, (x, y), radius)
    darker = (max(base_color[0] - 30, 0),
              max(base_color[1] - 30, 0),
              max(base_color[2] - 30, 0))
    pygame.draw.circle(surface, darker, (x + 2, y + 2), radius - 6)
    pygame.draw.circle(surface, (245, 245, 245), (x - 5, y - 6), 5)


def draw_info(surface, score, last_chain, game_over):
    info_x = 280
    text = font.render(f"Score: {score}", True, (30, 30, 30))
    surface.blit(text, (info_x, 50))
    chain_text = font.render(f"Last Chain: {last_chain}", True, (50, 50, 50))
    surface.blit(chain_text, (info_x, 80))
    control_text = font.render("←→ move  ↑ rotate", True, (50, 50, 50))
    surface.blit(control_text, (info_x, 120))
    control_text2 = font.render("↓ soft   R restart", True, (50, 50, 50))
    surface.blit(control_text2, (info_x, 145))

    if game_over:
        over = font.render("GAME OVER", True, (200, 40, 40))
        surface.blit(over, (info_x, 190))


def main():
    score = 0
    last_chain = 0
    fall_timer = 0
    fall_interval = 30
    current_pair = create_new_pair()
    game_over_flag = False

    state = "fall"             # "fall" or "clear"
    clear_groups = []
    clear_timer = 0
    current_chain = 0

    while True:
        clock.tick(FPS)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if not game_over_flag and state == "fall":
                    if event.key == pygame.K_LEFT:
                        current_pair.move(-1, 0, board)
                    elif event.key == pygame.K_RIGHT:
                        current_pair.move(1, 0, board)
                    elif event.key == pygame.K_DOWN:
                        moved = current_pair.move(0, 1, board)
                        if not moved:
                            lock_pair_to_board(current_pair, board)
                            apply_gravity(board)
                            groups = find_groups(board)
                            if groups:
                                state = "clear"
                                clear_groups = groups
                                clear_timer = 0
                                current_chain = 1
                                current_pair = None  # ← 演出中は表示しない
                            else:
                                if is_game_over(board):
                                    game_over_flag = True
                                else:
                                    current_pair = create_new_pair()
                    elif event.key == pygame.K_UP:
                        current_pair.rotate(board)
                if game_over_flag and event.key == pygame.K_r:
                    for x in range(COLS):
                        for y in range(ROWS):
                            board[x][y] = None
                    score = 0
                    last_chain = 0
                    current_pair = create_new_pair()
                    game_over_flag = False
                    state = "fall"

        if not game_over_flag:
            if state == "fall":
                fall_timer += 1
                if fall_timer >= fall_interval:
                    fall_timer = 0
                    moved = current_pair.move(0, 1, board)
                    if not moved:
                        lock_pair_to_board(current_pair, board)
                        apply_gravity(board)
                        groups = find_groups(board)
                        if groups:
                            state = "clear"
                            clear_groups = groups
                            clear_timer = 0
                            current_chain = 1
                            current_pair = None
                        else:
                            if is_game_over(board):
                                game_over_flag = True
                            else:
                                current_pair = create_new_pair()
            elif state == "clear":
                clear_timer += 1
                if clear_timer >= CLEAR_WAIT_FRAMES:
                    erased_count = 0
                    for g in clear_groups:
                        for (x, y) in g:
                            if board[x][y] is not None:
                                board[x][y] = None
                                erased_count += 1
                    apply_gravity(board)
                    gain = erased_count * 10 * current_chain
                    score += gain
                    groups = find_groups(board)
                    if groups:
                        clear_groups = groups
                        clear_timer = 0
                        current_chain += 1
                        last_chain = current_chain
                        # 次の連鎖の演出でも落下中のぷよは表示しない
                        current_pair = None
                    else:
                        last_chain = current_chain
                        current_chain = 0
                        if is_game_over(board):
                            game_over_flag = True
                        else:
                            current_pair = create_new_pair()
                            state = "fall"

        draw_background(screen)
        if state == "clear":
            cells = []
            for g in clear_groups:
                cells.extend(g)
            draw_board(screen, board, None, highlight_cells=cells)
        else:
            draw_board(screen, board, current_pair)
        draw_info(screen, score, last_chain, game_over_flag)
        pygame.display.flip()


if __name__ == "__main__":
    main()
