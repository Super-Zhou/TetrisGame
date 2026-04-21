import random
import sys
from dataclasses import dataclass

import pygame


# 窗口与布局参数
BASE_WINDOW_WIDTH = 760
BASE_WINDOW_HEIGHT = 860
MIN_WINDOW_WIDTH = 620
MIN_WINDOW_HEIGHT = 700
FPS = 60

GRID_COLS = 10
GRID_ROWS = 20
BASE_CELL_SIZE = 34
BASE_BOARD_X = 50
BASE_BOARD_Y = 70

# 颜色配置
BG_COLOR = (17, 22, 30)
PANEL_COLOR = (28, 36, 50)
PANEL_BORDER = (67, 83, 109)
GRID_LINE_COLOR = (45, 56, 76)
TEXT_COLOR = (235, 240, 248)
SUBTEXT_COLOR = (156, 170, 194)
GAME_OVER_COLOR = (230, 92, 92)
RULE_HIGHLIGHT_COLOR = (255, 209, 102)

PIECE_COLORS = {
    "I": (0, 196, 214),
    "O": (240, 202, 77),
    "T": (171, 91, 226),
    "S": (89, 201, 126),
    "Z": (225, 92, 92),
    "J": (89, 126, 230),
    "L": (230, 157, 89),
}

SHAPES = {
    "I": [[1, 1, 1, 1]],
    "O": [[1, 1], [1, 1]],
    "T": [[0, 1, 0], [1, 1, 1]],
    "S": [[0, 1, 1], [1, 1, 0]],
    "Z": [[1, 1, 0], [0, 1, 1]],
    "J": [[1, 0, 0], [1, 1, 1]],
    "L": [[0, 0, 1], [1, 1, 1]],
}

SCORE_RULE = {
    1: 10,
    2: 20,
    3: 30,
    4: 40,
}


@dataclass
class Piece:
    kind: str
    matrix: list[list[int]]
    x: int
    y: int


@dataclass
class Layout:
    cell_size: int
    board_x: int
    board_y: int
    board_width: int
    board_height: int
    side_panel_x: int
    side_panel_width: int
    next_panel_y: int
    next_panel_height: int
    score_panel_y: int
    score_panel_height: int
    scale: float


def build_layout(window_width: int, window_height: int) -> Layout:
    # 计算自适应布局，使棋盘与右侧面板随窗口缩放。
    scale = min(window_width / BASE_WINDOW_WIDTH, window_height / BASE_WINDOW_HEIGHT)
    top_margin = int(BASE_BOARD_Y * scale)
    outer_margin = int(40 * scale)
    panel_gap = int(30 * scale)
    vertical_gap = max(12, int(20 * scale))

    available_width = window_width - outer_margin * 2
    left_target_width = int(available_width * 0.66)
    min_right_width = 180
    side_panel_width = max(min_right_width, available_width - left_target_width - panel_gap)

    # 在满足窗口高度的前提下，让左侧主棋盘尽量接近 2/3 宽度。
    max_board_width_by_split = max(10, available_width - side_panel_width - panel_gap)
    max_board_height = max(20, window_height - top_margin - outer_margin)
    cell_size = max(18, min(max_board_width_by_split // GRID_COLS, max_board_height // GRID_ROWS))

    board_width = GRID_COLS * cell_size
    board_height = GRID_ROWS * cell_size
    board_x = max(outer_margin, int(BASE_BOARD_X * scale))
    board_y = top_margin

    side_panel_x = board_x + board_width + panel_gap
    side_panel_width = max(min_right_width, window_width - side_panel_x - outer_margin)

    # 右侧上下两个面板与左侧棋盘保持同一顶部和底部。
    next_panel_y = board_y
    next_panel_height = int((board_height - vertical_gap) * 0.38)
    score_panel_y = next_panel_y + next_panel_height + vertical_gap
    score_panel_height = board_height - next_panel_height - vertical_gap

    return Layout(
        cell_size=cell_size,
        board_x=board_x,
        board_y=board_y,
        board_width=board_width,
        board_height=board_height,
        side_panel_x=side_panel_x,
        side_panel_width=side_panel_width,
        next_panel_y=next_panel_y,
        next_panel_height=next_panel_height,
        score_panel_y=score_panel_y,
        score_panel_height=score_panel_height,
        scale=scale,
    )


def get_drop_interval(score: int) -> int:
    # 每增加 50 分提升一次下落速度；设置下限保证可玩性。
    return max(120, 500 - (score // 50) * 40)


def rotate_matrix(matrix: list[list[int]]) -> list[list[int]]:
    return [list(row) for row in zip(*matrix[::-1])]


def create_piece() -> Piece:
    kind = random.choice(list(SHAPES.keys()))
    matrix = [row[:] for row in SHAPES[kind]]
    x = GRID_COLS // 2 - len(matrix[0]) // 2
    return Piece(kind=kind, matrix=matrix, x=x, y=0)


def collides(board: list[list[str | None]], piece: Piece, dx: int = 0, dy: int = 0) -> bool:
    # 检查本次尝试移动后，是否发生越界或与已落地方块重叠。
    for r, row in enumerate(piece.matrix):
        for c, value in enumerate(row):
            if not value:
                continue
            x = piece.x + c + dx
            y = piece.y + r + dy
            if x < 0 or x >= GRID_COLS or y >= GRID_ROWS:
                return True
            if y >= 0 and board[y][x] is not None:
                return True
    return False


def lock_piece(board: list[list[str | None]], piece: Piece) -> None:
    for r, row in enumerate(piece.matrix):
        for c, value in enumerate(row):
            if not value:
                continue
            x = piece.x + c
            y = piece.y + r
            if 0 <= x < GRID_COLS and 0 <= y < GRID_ROWS:
                board[y][x] = piece.kind


def clear_lines(board: list[list[str | None]]) -> int:
    # 清除满行，并在顶部补充对应数量的空行。
    new_rows = [row for row in board if any(cell is None for cell in row)]
    lines_cleared = GRID_ROWS - len(new_rows)
    for _ in range(lines_cleared):
        new_rows.insert(0, [None for _ in range(GRID_COLS)])
    board[:] = new_rows
    return lines_cleared


def draw_panel(surface: pygame.Surface, rect: pygame.Rect) -> None:
    pygame.draw.rect(surface, PANEL_COLOR, rect, border_radius=10)
    pygame.draw.rect(surface, PANEL_BORDER, rect, width=2, border_radius=10)


def draw_board(
    surface: pygame.Surface, board: list[list[str | None]], piece: Piece, layout: Layout
) -> None:
    board_rect = pygame.Rect(layout.board_x, layout.board_y, layout.board_width, layout.board_height)
    draw_panel(surface, board_rect)

    for y in range(GRID_ROWS):
        for x in range(GRID_COLS):
            cell_rect = pygame.Rect(
                layout.board_x + x * layout.cell_size,
                layout.board_y + y * layout.cell_size,
                layout.cell_size,
                layout.cell_size,
            )
            pygame.draw.rect(surface, GRID_LINE_COLOR, cell_rect, width=1)
            kind = board[y][x]
            if kind:
                color = PIECE_COLORS[kind]
                fill_rect = cell_rect.inflate(-4, -4)
                pygame.draw.rect(surface, color, fill_rect, border_radius=6)

    for r, row in enumerate(piece.matrix):
        for c, value in enumerate(row):
            if not value:
                continue
            x = piece.x + c
            y = piece.y + r
            if y < 0:
                continue
            cell_rect = pygame.Rect(
                layout.board_x + x * layout.cell_size,
                layout.board_y + y * layout.cell_size,
                layout.cell_size,
                layout.cell_size,
            )
            fill_rect = cell_rect.inflate(-4, -4)
            pygame.draw.rect(surface, PIECE_COLORS[piece.kind], fill_rect, border_radius=6)


def draw_next_piece(
    surface: pygame.Surface,
    next_piece: Piece,
    layout: Layout,
    title_font: pygame.font.Font,
    value_font: pygame.font.Font,
) -> None:
    next_rect = pygame.Rect(
        layout.side_panel_x, layout.next_panel_y, layout.side_panel_width, layout.next_panel_height
    )
    draw_panel(surface, next_rect)

    title = title_font.render("NEXT", True, TEXT_COLOR)
    surface.blit(title, (next_rect.x + 18, next_rect.y + 16))

    preview_size = max(16, int(24 * layout.scale))
    matrix = next_piece.matrix
    width = len(matrix[0]) * preview_size
    height = len(matrix) * preview_size
    start_x = next_rect.centerx - width // 2
    start_y = next_rect.centery - height // 2 + 20

    for r, row in enumerate(matrix):
        for c, value in enumerate(row):
            if not value:
                continue
            cell_rect = pygame.Rect(
                start_x + c * preview_size,
                start_y + r * preview_size,
                preview_size,
                preview_size,
            )
            fill_rect = cell_rect.inflate(-4, -4)
            pygame.draw.rect(surface, PIECE_COLORS[next_piece.kind], fill_rect, border_radius=5)

    hint = value_font.render("UP: Rotate", True, SUBTEXT_COLOR)
    surface.blit(hint, (next_rect.x + 18, next_rect.bottom - 42))


def draw_score_panel(
    surface: pygame.Surface,
    score: int,
    lines: int,
    drop_interval: int,
    layout: Layout,
    title_font: pygame.font.Font,
    value_font: pygame.font.Font,
) -> None:
    score_rect = pygame.Rect(
        layout.side_panel_x, layout.score_panel_y, layout.side_panel_width, layout.score_panel_height
    )
    draw_panel(surface, score_rect)

    title = title_font.render("SCORE", True, TEXT_COLOR)
    surface.blit(title, (score_rect.x + 18, score_rect.y + 16))

    score_text = value_font.render(f"Points: {score}", True, TEXT_COLOR)
    lines_text = value_font.render(f"Lines:  {lines}", True, TEXT_COLOR)
    speed_text = value_font.render(f"Speed: {1000 // drop_interval}x", True, TEXT_COLOR)

    rule_title = value_font.render("Scoring Rule", True, RULE_HIGHLIGHT_COLOR)
    rule_1 = value_font.render("1 line  = 10 pts", True, RULE_HIGHLIGHT_COLOR)
    rule_2 = value_font.render("2 lines = 20 pts", True, RULE_HIGHLIGHT_COLOR)
    rule_3 = value_font.render("3 lines = 30 pts", True, RULE_HIGHLIGHT_COLOR)
    rule_4 = value_font.render("4 lines = 40 pts", True, RULE_HIGHLIGHT_COLOR)

    surface.blit(score_text, (score_rect.x + 18, score_rect.y + 76))
    surface.blit(lines_text, (score_rect.x + 18, score_rect.y + 126))
    surface.blit(speed_text, (score_rect.x + 18, score_rect.y + 176))
    surface.blit(rule_title, (score_rect.x + 18, score_rect.y + 226))
    surface.blit(rule_1, (score_rect.x + 18, score_rect.y + 266))
    surface.blit(rule_2, (score_rect.x + 18, score_rect.y + 296))
    surface.blit(rule_3, (score_rect.x + 18, score_rect.y + 326))
    surface.blit(rule_4, (score_rect.x + 18, score_rect.y + 356))


def run_game() -> None:
    pygame.init()
    pygame.display.set_caption("Tetris")

    screen = pygame.display.set_mode(
        (BASE_WINDOW_WIDTH, BASE_WINDOW_HEIGHT), pygame.RESIZABLE
    )
    clock = pygame.time.Clock()

    layout = build_layout(BASE_WINDOW_WIDTH, BASE_WINDOW_HEIGHT)

    title_font = pygame.font.SysFont("Arial", max(24, int(34 * layout.scale)), bold=True)
    panel_title_font = pygame.font.SysFont("Arial", max(18, int(26 * layout.scale)), bold=True)
    panel_value_font = pygame.font.SysFont("Arial", max(15, int(24 * layout.scale)))
    msg_font = pygame.font.SysFont("Arial", max(22, int(30 * layout.scale)), bold=True)

    board = [[None for _ in range(GRID_COLS)] for _ in range(GRID_ROWS)]
    current_piece = create_piece()
    next_piece = create_piece()

    score = 0
    cleared_lines = 0
    game_over = False

    drop_timer = 0
    drop_interval = get_drop_interval(score)

    while True:
        dt = clock.tick(FPS)
        drop_timer += dt

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit(0)

            if event.type == pygame.VIDEORESIZE:
                # 窗口尺寸变化时，重建布局并同步调整字体大小。
                width = max(MIN_WINDOW_WIDTH, event.w)
                height = max(MIN_WINDOW_HEIGHT, event.h)
                screen = pygame.display.set_mode((width, height), pygame.RESIZABLE)
                layout = build_layout(width, height)
                title_font = pygame.font.SysFont("Arial", max(24, int(34 * layout.scale)), bold=True)
                panel_title_font = pygame.font.SysFont(
                    "Arial", max(18, int(26 * layout.scale)), bold=True
                )
                panel_value_font = pygame.font.SysFont("Arial", max(15, int(24 * layout.scale)))
                msg_font = pygame.font.SysFont("Arial", max(22, int(30 * layout.scale)), bold=True)

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit(0)

                if game_over:
                    if event.key == pygame.K_r:
                        board = [[None for _ in range(GRID_COLS)] for _ in range(GRID_ROWS)]
                        current_piece = create_piece()
                        next_piece = create_piece()
                        score = 0
                        cleared_lines = 0
                        game_over = False
                        drop_timer = 0
                        drop_interval = get_drop_interval(score)
                    continue

                if event.key == pygame.K_LEFT and not collides(board, current_piece, dx=-1):
                    current_piece.x -= 1
                elif event.key == pygame.K_RIGHT and not collides(board, current_piece, dx=1):
                    current_piece.x += 1
                elif event.key == pygame.K_DOWN and not collides(board, current_piece, dy=1):
                    current_piece.y += 1
                elif event.key == pygame.K_UP:
                    old_matrix = current_piece.matrix
                    current_piece.matrix = rotate_matrix(current_piece.matrix)
                    if collides(board, current_piece):
                        current_piece.matrix = old_matrix
                elif event.key == pygame.K_SPACE:
                    while not collides(board, current_piece, dy=1):
                        current_piece.y += 1

        if not game_over and drop_timer >= drop_interval:
            drop_timer = 0
            if not collides(board, current_piece, dy=1):
                current_piece.y += 1
            else:
                lock_piece(board, current_piece)
                lines = clear_lines(board)
                if lines > 0:
                    # 分数增长会同步提高自动下落速度。
                    score += SCORE_RULE.get(lines, 0)
                    cleared_lines += lines
                    drop_interval = get_drop_interval(score)

                current_piece = next_piece
                next_piece = create_piece()
                if collides(board, current_piece):
                    game_over = True

        screen.fill(BG_COLOR)

        game_title = title_font.render("TETRIS", True, TEXT_COLOR)
        screen.blit(game_title, (layout.board_x, max(8, int(12 * layout.scale))))

        draw_board(screen, board, current_piece, layout)
        draw_next_piece(screen, next_piece, layout, panel_title_font, panel_value_font)
        draw_score_panel(
            screen, score, cleared_lines, drop_interval, layout, panel_title_font, panel_value_font
        )

        if game_over:
            over_text = msg_font.render("GAME OVER", True, GAME_OVER_COLOR)
            reset_text = panel_value_font.render("Press R to restart", True, TEXT_COLOR)
            text_x = layout.board_x + layout.board_width // 2 - over_text.get_width() // 2
            text_y = layout.board_y + layout.board_height // 2 - over_text.get_height()
            screen.blit(over_text, (text_x, text_y))
            screen.blit(
                reset_text,
                (layout.board_x + layout.board_width // 2 - reset_text.get_width() // 2, text_y + 40),
            )

        pygame.display.flip()


def main() -> None:
    run_game()


if __name__ == "__main__":
    main()
