import pygame
import random
import sys
import copy

# Initialize Pygame
pygame.init()

# Constants
SCREEN_WIDTH = 1200
SCREEN_HEIGHT = 800
GRID_WIDTH = 10
GRID_HEIGHT = 20
CELL_SIZE = 35
GAME_AREA_X = 50
GAME_AREA_Y = 50

# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GRAY = (128, 128, 128)
CYAN = (0, 255, 255)
BLUE = (0, 0, 255)
ORANGE = (255, 165, 0)
YELLOW = (255, 255, 0)
GREEN = (0, 255, 0)
PURPLE = (128, 0, 128)
RED = (255, 0, 0)

# Tetromino shapes
SHAPES = [
    [[1, 1, 1, 1]],  # I
    [[1, 1], [1, 1]],  # O
    [[1, 1, 1], [0, 1, 0]],  # T
    [[1, 1, 1], [1, 0, 0]],  # L
    [[1, 1, 1], [0, 0, 1]],  # J
    [[0, 1, 1], [1, 1, 0]],  # S
    [[1, 1, 0], [0, 1, 1]]   # Z
]

COLORS = [CYAN, YELLOW, PURPLE, ORANGE, BLUE, GREEN, RED]

class Tetromino:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.shape_index = random.randint(0, len(SHAPES) - 1)
        self.shape = SHAPES[self.shape_index]
        self.color = COLORS[self.shape_index]
        self.rotation = 0
    
    def rotate(self):
        # Rotate the shape 90 degrees clockwise
        rows = len(self.shape)
        cols = len(self.shape[0])
        rotated = [[0 for _ in range(rows)] for _ in range(cols)]
        
        for i in range(rows):
            for j in range(cols):
                rotated[j][rows - 1 - i] = self.shape[i][j]
        
        return rotated

class TetrisGame:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Tetris")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 36)
        self.small_font = pygame.font.Font(None, 24)
        
        self.grid = [[BLACK for _ in range(GRID_WIDTH)] for _ in range(GRID_HEIGHT)]
        self.current_piece = self.new_piece()
        self.next_piece = self.new_piece()
        self.score = 0
        self.lines_cleared = 0
        self.level = 1
        self.fall_time = 0
        self.fall_speed = 1000  # milliseconds
        self.game_over = False
        self.paused = False
        self.ai_enabled = True
        self.ai_think_time = 0
        self.ai_move_delay = 50  # milliseconds between AI moves
    
    def new_piece(self):
        return Tetromino(GRID_WIDTH // 2 - 1, 0)
    
    def valid_move(self, piece, dx=0, dy=0, rotated_shape=None):
        shape = rotated_shape if rotated_shape else piece.shape
        
        for y, row in enumerate(shape):
            for x, cell in enumerate(row):
                if cell:
                    new_x = piece.x + x + dx
                    new_y = piece.y + y + dy
                    
                    if new_x < 0 or new_x >= GRID_WIDTH:
                        return False
                    if new_y >= GRID_HEIGHT:
                        return False
                    if new_y >= 0 and self.grid[new_y][new_x] != BLACK:
                        return False
        
        return True
    
    def lock_piece(self):
        for y, row in enumerate(self.current_piece.shape):
            for x, cell in enumerate(row):
                if cell:
                    grid_y = self.current_piece.y + y
                    grid_x = self.current_piece.x + x
                    if grid_y >= 0:
                        self.grid[grid_y][grid_x] = self.current_piece.color
        
        self.clear_lines()
        self.current_piece = self.next_piece
        self.next_piece = self.new_piece()
        
        if not self.valid_move(self.current_piece):
            self.game_over = True
    
    def clear_lines(self):
        lines_to_clear = []
        
        for y in range(GRID_HEIGHT):
            if all(cell != BLACK for cell in self.grid[y]):
                lines_to_clear.append(y)
        
        for y in lines_to_clear:
            del self.grid[y]
            self.grid.insert(0, [BLACK for _ in range(GRID_WIDTH)])
        
        num_lines = len(lines_to_clear)
        if num_lines > 0:
            self.lines_cleared += num_lines
            self.score += num_lines * 100 * self.level
            self.level = self.lines_cleared // 10 + 1
            self.fall_speed = max(100, 1000 - (self.level - 1) * 100)
    
    def move_piece(self, dx, dy):
        if self.valid_move(self.current_piece, dx, dy):
            self.current_piece.x += dx
            self.current_piece.y += dy
            return True
        return False
    
    def rotate_piece(self):
        rotated = self.current_piece.rotate()
        if self.valid_move(self.current_piece, rotated_shape=rotated):
            self.current_piece.shape = rotated
    
    def drop_piece(self):
        if not self.move_piece(0, 1):
            self.lock_piece()
    
    def hard_drop(self):
        while self.move_piece(0, 1):
            pass
        self.lock_piece()
    
    def get_all_rotations(self, piece):
        rotations = []
        current_shape = piece.shape
        for _ in range(4):  # Max 4 rotations for any piece
            rotations.append(current_shape)
            # Create temporary piece to test rotation
            temp_piece = Tetromino(piece.x, piece.y)
            temp_piece.shape = current_shape
            current_shape = temp_piece.rotate()
        return rotations
    
    def calculate_board_state(self, grid, piece, x, y, shape):
        # Simulate placing piece at position
        test_grid = [row[:] for row in grid]
        
        for py, row in enumerate(shape):
            for px, cell in enumerate(row):
                if cell:
                    grid_y = y + py
                    grid_x = x + px
                    if 0 <= grid_y < GRID_HEIGHT and 0 <= grid_x < GRID_WIDTH:
                        test_grid[grid_y][grid_x] = piece.color
        
        return test_grid
    
    def evaluate_position(self, grid, piece, x, y, shape):
        if not self.valid_move(piece, x - piece.x, y - piece.y, shape):
            return float('-inf')
        
        test_grid = self.calculate_board_state(grid, piece, x, y, shape)
        
        # Calculate metrics
        holes = 0
        height_sum = 0
        complete_lines = 0
        bumpiness = 0
        prev_height = 0
        
        for x in range(GRID_WIDTH):
            # Find column height
            column_height = 0
            for y in range(GRID_HEIGHT):
                if test_grid[y][x] != BLACK:
                    column_height = GRID_HEIGHT - y
                    break
            
            height_sum += column_height
            
            # Calculate bumpiness
            if x > 0:
                bumpiness += abs(column_height - prev_height)
            prev_height = column_height
            
            # Count holes
            block_found = False
            for y in range(GRID_HEIGHT):
                if test_grid[y][x] != BLACK:
                    block_found = True
                elif block_found and test_grid[y][x] == BLACK:
                    holes += 1
        
        # Count complete lines
        for y in range(GRID_HEIGHT):
            if all(cell != BLACK for cell in test_grid[y]):
                complete_lines += 1
        
        # AI scoring weights (tuned for unbeatable play)
        score = (
            complete_lines * 1000 +      # Huge bonus for line clears
            holes * -500 +               # Heavy penalty for holes
            height_sum * -10 +           # Small penalty for height
            bumpiness * -30 +            # Penalty for uneven surface
            (y if y < GRID_HEIGHT - 3 else -1000)  # Prefer lower placement
        )
        
        return score
    
    def find_best_move(self):
        best_score = float('-inf')
        best_x = self.current_piece.x
        best_y = self.current_piece.y
        best_shape = self.current_piece.shape
        
        rotations = self.get_all_rotations(self.current_piece)
        
        for rotation in rotations:
            # Try all possible x positions
            for x in range(-2, GRID_WIDTH + 2):
                if self.valid_move(self.current_piece, x - self.current_piece.x, 0, rotation):
                    # Find lowest possible y for this x position
                    y = self.current_piece.y
                    while self.valid_move(self.current_piece, x - self.current_piece.x, y - self.current_piece.y + 1, rotation):
                        y += 1
                    
                    score = self.evaluate_position(self.grid, self.current_piece, x, y, rotation)
                    
                    if score > best_score:
                        best_score = score
                        best_x = x
                        best_y = y
                        best_shape = rotation
        
        return best_x, best_y, best_shape
    
    def ai_play(self):
        if self.ai_think_time < self.ai_move_delay:
            return
        
        best_x, best_y, best_shape = self.find_best_move()
        
        # First, rotate to correct orientation
        if best_shape != self.current_piece.shape:
            self.rotate_piece()
        # Then move horizontally
        elif best_x < self.current_piece.x:
            self.move_piece(-1, 0)
        elif best_x > self.current_piece.x:
            self.move_piece(1, 0)
        # Finally, hard drop when in position
        elif best_x == self.current_piece.x and best_shape == self.current_piece.shape:
            self.hard_drop()
        
        self.ai_think_time = 0
    
    def draw_grid(self):
        # Draw game border
        pygame.draw.rect(self.screen, WHITE, 
                        (GAME_AREA_X - 2, GAME_AREA_Y - 2, 
                         GRID_WIDTH * CELL_SIZE + 4, GRID_HEIGHT * CELL_SIZE + 4), 2)
        
        # Draw grid cells
        for y in range(GRID_HEIGHT):
            for x in range(GRID_WIDTH):
                rect = pygame.Rect(GAME_AREA_X + x * CELL_SIZE, 
                                  GAME_AREA_Y + y * CELL_SIZE, 
                                  CELL_SIZE, CELL_SIZE)
                pygame.draw.rect(self.screen, self.grid[y][x], rect)
                pygame.draw.rect(self.screen, GRAY, rect, 1)
    
    def draw_piece(self, piece):
        for y, row in enumerate(piece.shape):
            for x, cell in enumerate(row):
                if cell:
                    rect = pygame.Rect(GAME_AREA_X + (piece.x + x) * CELL_SIZE,
                                      GAME_AREA_Y + (piece.y + y) * CELL_SIZE,
                                      CELL_SIZE, CELL_SIZE)
                    pygame.draw.rect(self.screen, piece.color, rect)
                    pygame.draw.rect(self.screen, WHITE, rect, 2)
    
    def draw_next_piece(self):
        next_x = GAME_AREA_X + GRID_WIDTH * CELL_SIZE + 50
        next_y = GAME_AREA_Y + 50
        
        text = self.small_font.render("Next:", True, WHITE)
        self.screen.blit(text, (next_x, next_y))
        
        for y, row in enumerate(self.next_piece.shape):
            for x, cell in enumerate(row):
                if cell:
                    rect = pygame.Rect(next_x + x * 20, next_y + 30 + y * 20, 20, 20)
                    pygame.draw.rect(self.screen, self.next_piece.color, rect)
                    pygame.draw.rect(self.screen, WHITE, rect, 1)
    
    def draw_info(self):
        info_x = GAME_AREA_X + GRID_WIDTH * CELL_SIZE + 50
        info_y = GAME_AREA_Y + 150
        
        score_text = self.small_font.render(f"Score: {self.score}", True, WHITE)
        self.screen.blit(score_text, (info_x, info_y))
        
        lines_text = self.small_font.render(f"Lines: {self.lines_cleared}", True, WHITE)
        self.screen.blit(lines_text, (info_x, info_y + 30))
        
        level_text = self.small_font.render(f"Level: {self.level}", True, WHITE)
        self.screen.blit(level_text, (info_x, info_y + 60))
        
        ai_status = "AI: ON" if self.ai_enabled else "AI: OFF"
        ai_color = GREEN if self.ai_enabled else GRAY
        ai_text = self.small_font.render(ai_status, True, ai_color)
        self.screen.blit(ai_text, (info_x, info_y + 90))
    
    def draw_game_over(self):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        overlay.set_alpha(128)
        overlay.fill(BLACK)
        self.screen.blit(overlay, (0, 0))
        
        game_over_text = self.font.render("GAME OVER", True, RED)
        text_rect = game_over_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 50))
        self.screen.blit(game_over_text, text_rect)
        
        score_text = self.font.render(f"Final Score: {self.score}", True, WHITE)
        text_rect = score_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
        self.screen.blit(score_text, text_rect)
        
        restart_text = self.small_font.render("Press SPACE to restart or ESC to quit", True, WHITE)
        text_rect = restart_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 50))
        self.screen.blit(restart_text, text_rect)
    
    def draw_paused(self):
        pause_text = self.font.render("PAUSED", True, YELLOW)
        text_rect = pause_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
        self.screen.blit(pause_text, text_rect)
    
    def reset_game(self):
        self.grid = [[BLACK for _ in range(GRID_WIDTH)] for _ in range(GRID_HEIGHT)]
        self.current_piece = self.new_piece()
        self.next_piece = self.new_piece()
        self.score = 0
        self.lines_cleared = 0
        self.level = 1
        self.fall_speed = 1000
        self.game_over = False
        self.paused = False
        self.ai_enabled = True
        self.ai_think_time = 0
    
    def run(self):
        running = True
        
        while running:
            dt = self.clock.tick(60)  # 60 FPS
            
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                
                if event.type == pygame.KEYDOWN:
                    if self.game_over:
                        if event.key == pygame.K_SPACE:
                            self.reset_game()
                        elif event.key == pygame.K_ESCAPE:
                            running = False
                    else:
                        if event.key == pygame.K_ESCAPE:
                            running = False
                        elif event.key == pygame.K_p:
                            self.paused = not self.paused
                        elif event.key == pygame.K_a:
                            self.ai_enabled = not self.ai_enabled
                            self.ai_think_time = 0
                        elif not self.paused and not self.ai_enabled:
                            if event.key == pygame.K_LEFT:
                                self.move_piece(-1, 0)
                            elif event.key == pygame.K_RIGHT:
                                self.move_piece(1, 0)
                            elif event.key == pygame.K_DOWN:
                                self.drop_piece()
                            elif event.key == pygame.K_UP:
                                self.rotate_piece()
                            elif event.key == pygame.K_SPACE:
                                self.hard_drop()
            
            if not self.game_over and not self.paused:
                if self.ai_enabled:
                    self.ai_think_time += dt
                    self.ai_play()
                else:
                    self.fall_time += dt
                    if self.fall_time >= self.fall_speed:
                        self.drop_piece()
                        self.fall_time = 0
            
            # Draw everything
            self.screen.fill(BLACK)
            self.draw_grid()
            if not self.game_over:
                self.draw_piece(self.current_piece)
            self.draw_next_piece()
            self.draw_info()
            
            if self.game_over:
                self.draw_game_over()
            elif self.paused:
                self.draw_paused()
            
            # Draw controls
            controls_y = GAME_AREA_Y + GRID_HEIGHT * CELL_SIZE + 20
            controls = [
                "Controls:",
                "← → : Move",
                "↓ : Soft drop",
                "↑ : Rotate",
                "SPACE : Hard drop",
                "P : Pause",
                "A : Toggle AI",
                "ESC : Quit"
            ]
            for i, text in enumerate(controls):
                control_text = self.small_font.render(text, True, WHITE)
                self.screen.blit(control_text, (GAME_AREA_X, controls_y + i * 25))
            
            pygame.display.flip()
        
        pygame.quit()
        sys.exit()

if __name__ == "__main__":
    game = TetrisGame()
    game.run()