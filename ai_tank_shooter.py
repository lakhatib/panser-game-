import pygame
import math
import random
import json
import os
from enum import Enum

# Initialize Pygame
pygame.init()

# Constants
SCREEN_WIDTH = 1200
SCREEN_HEIGHT = 800
FPS = 60

# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
BLUE = (0, 0, 255)
YELLOW = (255, 255, 0)
GRAY = (128, 128, 128)
DARK_GRAY = (64, 64, 64)
BROWN = (139, 69, 19)
SAND = (238, 203, 173)
CAMO_GREEN = (107, 142, 35)
CAMO_BROWN = (160, 82, 45)

class GameState(Enum):
    MENU = 0
    PLAYING = 1
    GAME_OVER = 2
    PAUSED = 3
    LEVEL_SELECT = 4

class Level:
    def __init__(self, level_id, name, ai_skill, ai_health, player_health, map_type, description):
        self.level_id = level_id
        self.name = name
        self.ai_skill = ai_skill
        self.ai_health = ai_health
        self.player_health = player_health
        self.map_type = map_type
        self.description = description
        self.unlocked = level_id == 1
        # Calculate enemy count based on level
        self.enemy_count = 1 + (level_id - 1) // 2  # 1,1,2,2,3,3,4,4,5,6

# Level configurations
LEVELS = [
    Level(1, "Training Ground", 0.3, 75, 100, "open", "Easy AI, open field - 1 enemy"),
    Level(2, "Desert Storm", 0.4, 80, 100, "desert", "Medium AI, some obstacles - 1 enemy"),
    Level(3, "Urban Warfare", 0.5, 85, 95, "urban", "Hard AI, many buildings - 2 enemies"),
    Level(4, "Mountain Pass", 0.6, 90, 90, "mountain", "Very hard AI, narrow passages - 2 enemies"),
    Level(5, "Fortress Siege", 0.7, 95, 85, "fortress", "Expert AI, fortress defense - 3 enemies"),
    Level(6, "Tank Battalion", 0.75, 100, 80, "desert", "Elite AI, open desert - 3 enemies"),
    Level(7, "City Battle", 0.8, 105, 75, "urban", "Master AI, urban warfare - 4 enemies"),
    Level(8, "Mountain Fortress", 0.85, 110, 70, "mountain", "Legendary AI, mountain fortress - 4 enemies"),
    Level(9, "Elite Division", 0.9, 115, 65, "fortress", "Mythic AI, heavy defense - 5 enemies"),
    Level(10, "Final Showdown", 1.0, 120, 60, "elite", "Ultimate AI, final battle - 6 enemies")
]

class Bullet:
    def __init__(self, x, y, angle, owner, damage=25):
        self.x = x
        self.y = y
        self.angle = angle
        self.speed = 8
        self.owner = owner
        self.damage = damage
        self.radius = 3
        self.lifetime = 120  # frames
        
    def update(self):
        self.x += math.cos(math.radians(self.angle)) * self.speed
        self.y += math.sin(math.radians(self.angle)) * self.speed
        self.lifetime -= 1
        return self.lifetime > 0 and 0 < self.x < SCREEN_WIDTH and 0 < self.y < SCREEN_HEIGHT
    
    def draw(self, screen):
        pygame.draw.circle(screen, YELLOW, (int(self.x), int(self.y)), self.radius)

class Tank:
    def __init__(self, x, y, color, is_player=False):
        self.x = x
        self.y = y
        self.angle = 0
        self.turret_angle = 0
        self.color = color
        self.is_player = is_player
        self.speed = 3 if is_player else 2
        self.health = 100
        self.max_health = 100
        self.size = 20
        self.reload_time = 0
        self.reload_delay = 30 if is_player else 40
        self.alive = True
        
    def update(self):
        if self.reload_time > 0:
            self.reload_time -= 1
    
    def move(self, dx, dy, obstacles):
        new_x = self.x + dx * self.speed
        new_y = self.y + dy * self.speed
        
        # Check boundaries
        if self.size < new_x < SCREEN_WIDTH - self.size:
            self.x = new_x
        if self.size < new_y < SCREEN_HEIGHT - self.size:
            self.y = new_y
            
        # Check obstacle collision
        tank_rect = pygame.Rect(self.x - self.size, self.y - self.size, 
                               self.size * 2, self.size * 2)
        for obstacle in obstacles:
            if tank_rect.colliderect(obstacle):
                # Move back
                self.x -= dx * self.speed
                self.y -= dy * self.speed
                break
    
    def rotate_turret(self, target_x, target_y):
        dx = target_x - self.x
        dy = target_y - self.y
        self.turret_angle = math.degrees(math.atan2(dy, dx))
    
    def shoot(self):
        if self.reload_time <= 0 and self.alive:
            self.reload_time = self.reload_delay
            bullet_x = self.x + math.cos(math.radians(self.turret_angle)) * (self.size + 10)
            bullet_y = self.y + math.sin(math.radians(self.turret_angle)) * (self.size + 10)
            return Bullet(bullet_x, bullet_y, self.turret_angle, self)
        return None
    
    def take_damage(self, damage):
        self.health -= damage
        if self.health <= 0:
            self.health = 0
            self.alive = False
    
    def draw(self, screen):
        if not self.alive:
            return
            
        # Draw tank body
        pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), self.size)
        pygame.draw.circle(screen, BLACK, (int(self.x), int(self.y)), self.size, 2)
        
        # Draw turret
        turret_length = self.size + 15
        turret_end_x = self.x + math.cos(math.radians(self.turret_angle)) * turret_length
        turret_end_y = self.y + math.sin(math.radians(self.turret_angle)) * turret_length
        pygame.draw.line(screen, DARK_GRAY, (self.x, self.y), 
                        (turret_end_x, turret_end_y), 5)
        
        # Draw health bar
        bar_width = 40
        bar_height = 6
        bar_x = self.x - bar_width // 2
        bar_y = self.y - self.size - 15
        
        pygame.draw.rect(screen, RED, (bar_x, bar_y, bar_width, bar_height))
        health_width = int(bar_width * (self.health / self.max_health))
        pygame.draw.rect(screen, GREEN, (bar_x, bar_y, health_width, bar_height))
        pygame.draw.rect(screen, BLACK, (bar_x, bar_y, bar_width, bar_height), 1)

class AILearningSystem:
    def __init__(self):
        self.learning_data = {
            'hit_positions': [],
            'dodge_patterns': [],
            'successful_angles': [],
            'player_positions': [],
            'outcomes': []
        }
        self.weights = {
            'distance': 0.3,
            'angle_to_player': 0.4,
            'cover_usage': 0.2,
            'prediction': 0.1
        }
        self.battle_count = 0
        self.hits_taken = 0
        self.hits_landed = 0
        
    def record_hit(self, x, y, was_hit_by_ai):
        self.learning_data['hit_positions'].append((x, y))
        if was_hit_by_ai:
            self.hits_landed += 1
        else:
            self.hits_taken += 1
    
    def record_player_position(self, x, y):
        self.learning_data['player_positions'].append((x, y))
        # Keep only last 50 positions
        if len(self.learning_data['player_positions']) > 50:
            self.learning_data['player_positions'].pop(0)
    
    def predict_player_position(self):
        if len(self.learning_data['player_positions']) < 3:
            return None
            
        # Simple linear prediction based on last few positions
        positions = self.learning_data['player_positions'][-3:]
        if len(positions) >= 2:
            dx = positions[-1][0] - positions[-2][0]
            dy = positions[-1][1] - positions[-2][1]
            predicted_x = positions[-1][0] + dx * 2
            predicted_y = positions[-1][1] + dy * 2
            return (predicted_x, predicted_y)
        return None
    
    def evaluate_position(self, tank_x, tank_y, player_x, player_y):
        distance = math.sqrt((player_x - tank_x)**2 + (player_y - tank_y)**2)
        angle_to_player = math.degrees(math.atan2(player_y - tank_y, player_x - tank_x))
        
        # Normalize score (lower is better for AI positioning)
        distance_score = min(distance / 500, 1.0)
        angle_score = abs(angle_to_player) / 180
        
        return (distance_score * self.weights['distance'] + 
                angle_score * self.weights['angle_to_player'])
    
    def update_weights(self):
        # Adaptive learning - adjust weights based on performance
        if self.battle_count > 0:
            hit_rate = self.hits_landed / max(1, self.hits_landed + self.hits_taken)
            
            if hit_rate < 0.3:  # Poor performance
                self.weights['prediction'] = min(0.3, self.weights['prediction'] + 0.05)
                self.weights['angle_to_player'] = min(0.5, self.weights['angle_to_player'] + 0.05)
            elif hit_rate > 0.7:  # Good performance
                self.weights['distance'] = max(0.2, self.weights['distance'] - 0.02)
    
    def get_stats(self):
        return {
            'battles': self.battle_count,
            'hits_taken': self.hits_taken,
            'hits_landed': self.hits_landed,
            'accuracy': self.hits_landed / max(1, self.hits_landed + self.hits_taken) * 100
        }

class AITank(Tank):
    def __init__(self, x, y):
        super().__init__(x, y, CAMO_GREEN, is_player=False)
        self.learning_system = AILearningSystem()
        self.target_position = None
        self.movement_timer = 0
        self.reaction_time = random.randint(10, 30)
        self.skill_level = 0.5  # Starts at 50%, improves over time
        
    def update_ai(self, player, obstacles, bullets):
        if not self.alive or not player.alive:
            return
            
        self.movement_timer += 1
        
        # Record player position for learning
        self.learning_system.record_player_position(player.x, player.y)
        
        # React with some delay based on skill level
        if self.movement_timer < self.reaction_time * (2 - self.skill_level):
            return
            
        # Predict player movement
        predicted_pos = self.learning_system.predict_player_position()
        target_x, target_y = predicted_pos if predicted_pos else (player.x, player.y)
        
        # Rotate turret towards predicted position
        self.rotate_turret(target_x, target_y)
        
        # Movement strategy
        self.movement_timer = 0
        self.reaction_time = random.randint(10, 30)
        
        # Decide movement based on distance and angle
        distance = math.sqrt((player.x - self.x)**2 + (player.y - self.y)**2)
        
        if distance < 200:  # Too close, back away
            angle_away = math.degrees(math.atan2(self.y - player.y, self.x - player.x))
            dx = math.cos(math.radians(angle_away))
            dy = math.sin(math.radians(angle_away))
            self.move(dx, dy, obstacles)
        elif distance > 400:  # Too far, get closer
            angle_to_player = math.degrees(math.atan2(player.y - self.y, player.x - self.x))
            dx = math.cos(math.radians(angle_to_player))
            dy = math.sin(math.radians(angle_to_player))
            self.move(dx, dy, obstacles)
        else:  # Good distance, strafe
            strafe_angle = math.degrees(math.atan2(player.y - self.y, player.x - self.x)) + 90
            if random.random() < 0.5:
                strafe_angle -= 180
            dx = math.cos(math.radians(strafe_angle))
            dy = math.sin(math.radians(strafe_angle))
            self.move(dx, dy, obstacles)
        
        # Shoot based on skill level and angle alignment
        angle_diff = abs(self.turret_angle - math.degrees(math.atan2(player.y - self.y, player.x - self.x)))
        if angle_diff < 15 * (2 - self.skill_level):  # Better accuracy with higher skill
            if random.random() < self.skill_level * 0.8:  # Shoot more often with higher skill
                return self.shoot()
        
        return None
    
    def learn_from_battle(self):
        self.learning_system.battle_count += 1
        self.learning_system.update_weights()
        
        # Improve skill level over time
        if self.learning_system.battle_count % 5 == 0:
            self.skill_level = min(1.0, self.skill_level + 0.05)
            self.reload_delay = max(20, 40 - int(self.skill_level * 15))

class WarField:
    def __init__(self, map_type="desert"):
        self.obstacles = []
        self.map_type = map_type
        self.generate_map()
    
    def generate_map(self):
        self.obstacles = []
        
        if self.map_type == "open":
            # Very few obstacles for training
            for _ in range(3):
                x = random.randint(200, SCREEN_WIDTH - 200)
                y = random.randint(200, SCREEN_HEIGHT - 200)
                self.obstacles.append(pygame.Rect(x, y, 40, 40))
                
        elif self.map_type == "desert":
            # Original desert map
            for _ in range(15):
                x = random.randint(100, SCREEN_WIDTH - 100)
                y = random.randint(100, SCREEN_HEIGHT - 100)
                width = random.randint(30, 80)
                height = random.randint(30, 80)
                
                new_rect = pygame.Rect(x, y, width, height)
                valid = True
                for obstacle in self.obstacles:
                    if new_rect.colliderect(obstacle):
                        valid = False
                        break
                
                if valid:
                    self.obstacles.append(new_rect)
            
            for _ in range(5):
                x = random.randint(50, SCREEN_WIDTH - 150)
                y = random.randint(50, SCREEN_HEIGHT - 50)
                if random.random() < 0.5:
                    width = random.randint(100, 200)
                    height = 20
                else:
                    width = 20
                    height = random.randint(100, 200)
                
                self.obstacles.append(pygame.Rect(x, y, width, height))
                
        elif self.map_type == "urban":
            # Many buildings like urban environment
            for _ in range(25):
                x = random.randint(50, SCREEN_WIDTH - 100)
                y = random.randint(50, SCREEN_HEIGHT - 100)
                width = random.randint(40, 100)
                height = random.randint(40, 100)
                
                new_rect = pygame.Rect(x, y, width, height)
                valid = True
                for obstacle in self.obstacles:
                    if new_rect.colliderect(obstacle):
                        valid = False
                        break
                
                if valid:
                    self.obstacles.append(new_rect)
                    
        elif self.map_type == "mountain":
            # Narrow passages and mountain terrain
            # Create horizontal barriers with gaps
            for i in range(3):
                y = 150 + i * 200
                gap_start = random.randint(100, SCREEN_WIDTH - 200)
                gap_width = random.randint(80, 120)
                
                # Left barrier
                if gap_start > 50:
                    self.obstacles.append(pygame.Rect(0, y, gap_start, 30))
                # Right barrier
                if gap_start + gap_width < SCREEN_WIDTH - 50:
                    self.obstacles.append(pygame.Rect(gap_start + gap_width, y, 
                                                     SCREEN_WIDTH - gap_start - gap_width, 30))
            
            # Add some random rocks
            for _ in range(8):
                x = random.randint(100, SCREEN_WIDTH - 100)
                y = random.randint(100, SCREEN_HEIGHT - 100)
                self.obstacles.append(pygame.Rect(x, y, 50, 50))
                
        elif self.map_type == "fortress":
            # Fortress-like structure with defensive positions
            # Outer walls
            self.obstacles.append(pygame.Rect(SCREEN_WIDTH//2 - 150, 100, 300, 20))
            self.obstacles.append(pygame.Rect(SCREEN_WIDTH//2 - 150, SCREEN_HEIGHT - 120, 300, 20))
            self.obstacles.append(pygame.Rect(SCREEN_WIDTH//2 - 150, 100, 20, 200))
            self.obstacles.append(pygame.Rect(SCREEN_WIDTH//2 + 130, 100, 20, 200))
            
            # Inner structures
            for i in range(4):
                x = SCREEN_WIDTH//2 - 100 + i * 60
                y = SCREEN_HEIGHT//2 - 50
                self.obstacles.append(pygame.Rect(x, y, 40, 40))
                
        elif self.map_type == "elite":
            # Complex maze-like structure
            # Create maze walls
            for i in range(8):
                if i % 2 == 0:
                    x = 100 + (i // 2) * 200
                    y = random.randint(50, SCREEN_HEIGHT - 150)
                    width = 20
                    height = random.randint(100, 200)
                else:
                    x = random.randint(100, SCREEN_WIDTH - 150)
                    y = 100 + (i // 2) * 150
                    width = random.randint(100, 200)
                    height = 20
                
                self.obstacles.append(pygame.Rect(x, y, width, height))
            
            # Add strategic cover positions
            for _ in range(10):
                x = random.randint(50, SCREEN_WIDTH - 100)
                y = random.randint(50, SCREEN_HEIGHT - 100)
                self.obstacles.append(pygame.Rect(x, y, 30, 30))
    
    def draw(self, screen):
        # Different backgrounds for different map types
        if self.map_type == "open":
            screen.fill((200, 220, 200))  # Light green for training ground
        elif self.map_type == "desert":
            screen.fill(SAND)
        elif self.map_type == "urban":
            screen.fill((100, 100, 100))  # Gray for urban
        elif self.map_type == "mountain":
            screen.fill((139, 119, 101))  # Brown for mountain
        elif self.map_type == "fortress":
            screen.fill((80, 80, 80))  # Dark gray for fortress
        elif self.map_type == "elite":
            screen.fill((50, 50, 50))  # Very dark for elite
        
        # Draw grid pattern
        grid_color = (40, 40, 40) if self.map_type in ["fortress", "elite"] else (228, 193, 163)
        for x in range(0, SCREEN_WIDTH, 50):
            pygame.draw.line(screen, grid_color, (x, 0), (x, SCREEN_HEIGHT), 1)
        for y in range(0, SCREEN_HEIGHT, 50):
            pygame.draw.line(screen, grid_color, (0, y), (SCREEN_WIDTH, y), 1)
        
        # Draw obstacles with different styles based on map type
        for obstacle in self.obstacles:
            if self.map_type == "urban":
                color = (70, 70, 70)  # Dark gray for buildings
            elif self.map_type == "mountain":
                color = (101, 67, 33)  # Dark brown for rocks
            elif self.map_type == "fortress":
                color = (60, 60, 60)  # Very dark gray for fortress walls
            elif self.map_type == "elite":
                color = (30, 30, 30)  # Almost black for elite
            else:
                color = BROWN
            
            pygame.draw.rect(screen, color, obstacle)
            pygame.draw.rect(screen, BLACK, obstacle, 2)
            
            # Add texture
            for i in range(0, obstacle.width, 15):
                for j in range(0, obstacle.height, 15):
                    if (i + j) % 30 == 0:
                        pygame.draw.circle(screen, DARK_GRAY, 
                                         (obstacle.x + i, obstacle.y + j), 3)

class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("AI Tank Shooter - Multiple Levels")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 36)
        self.small_font = pygame.font.Font(None, 24)
        self.title_font = pygame.font.Font(None, 72)
        
        self.current_level = 1
        self.state = GameState.MENU
        self.selected_level = 1
        
        # Load unlocked levels (in real game, this would be from a save file)
        for level in LEVELS:
            if level.level_id == 1:
                level.unlocked = True
        
        self.reset_game()
        
    def reset_game(self):
        level = LEVELS[self.current_level - 1]
        self.war_field = WarField(level.map_type)
        self.player = Tank(200, SCREEN_HEIGHT // 2, BLUE, is_player=True)
        self.player.health = level.player_health
        self.player.max_health = level.player_health
        
        # Create multiple enemy tanks
        self.enemy_tanks = []
        for i in range(level.enemy_count):
            x = SCREEN_WIDTH - 200 - (i * 150)  # Spread out enemies
            y = SCREEN_HEIGHT // 2 + (i - level.enemy_count // 2) * 100
            enemy_tank = AITank(x, y)
            enemy_tank.health = level.ai_health
            enemy_tank.max_health = level.ai_health
            enemy_tank.skill_level = level.ai_skill
            self.enemy_tanks.append(enemy_tank)
        
        self.bullets = []
        self.battle_count = 0
        
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if self.state == GameState.PLAYING or self.state == GameState.PAUSED:
                        self.state = GameState.MENU
                    else:
                        return False
                        
                if self.state == GameState.MENU:
                    if event.key == pygame.K_SPACE:
                        self.state = GameState.LEVEL_SELECT
                    elif event.key == pygame.K_1:
                        self.current_level = 1
                        self.reset_game()
                        self.state = GameState.PLAYING
                        
                elif self.state == GameState.LEVEL_SELECT:
                    if event.key == pygame.K_ESCAPE:
                        self.state = GameState.MENU
                    elif event.key == pygame.K_UP:
                        self.selected_level = max(1, self.selected_level - 1)
                    elif event.key == pygame.K_DOWN:
                        self.selected_level = min(len(LEVELS), self.selected_level + 1)
                    elif event.key == pygame.K_RETURN:
                        if LEVELS[self.selected_level - 1].unlocked:
                            self.current_level = self.selected_level
                            self.reset_game()
                            self.state = GameState.PLAYING
                            
                elif self.state == GameState.PLAYING:
                    if event.key == pygame.K_p:
                        self.state = GameState.PAUSED
                    elif event.key == pygame.K_ESCAPE:
                        self.state = GameState.MENU
                        
                elif self.state == GameState.PAUSED:
                    if event.key == pygame.K_p:
                        self.state = GameState.PLAYING
                    elif event.key == pygame.K_ESCAPE:
                        self.state = GameState.MENU
                        
                elif self.state == GameState.GAME_OVER:
                    if event.key == pygame.K_r:
                        self.reset_game()
                        self.state = GameState.PLAYING
                    elif event.key == pygame.K_SPACE:
                        # Unlock next level if player won
                        if self.player.alive and self.current_level < len(LEVELS):
                            LEVELS[self.current_level].unlocked = True
                        self.state = GameState.LEVEL_SELECT
                    elif event.key == pygame.K_ESCAPE:
                        self.state = GameState.MENU
        
        return True
    
    def handle_input(self):
        if self.state != GameState.PLAYING or not self.player.alive:
            return
            
        keys = pygame.key.get_pressed()
        dx, dy = 0, 0
        
        if keys[pygame.K_w] or keys[pygame.K_UP]:
            dy = -1
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:
            dy = 1
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            dx = -1
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            dx = 1
            
        if dx != 0 or dy != 0:
            self.player.move(dx, dy, self.war_field.obstacles)
        
        # Rotate turret towards mouse
        mouse_x, mouse_y = pygame.mouse.get_pos()
        self.player.rotate_turret(mouse_x, mouse_y)
        
        # Shoot with mouse click
        if pygame.mouse.get_pressed()[0]:
            bullet = self.player.shoot()
            if bullet:
                self.bullets.append(bullet)
    
    def update(self):
        if self.state != GameState.PLAYING:
            return
            
        # Update player
        self.player.update()
        
        # Update all enemy tanks
        for enemy_tank in self.enemy_tanks:
            enemy_tank.update()
        
        # AI decision making for all enemies
        for enemy_tank in self.enemy_tanks:
            if enemy_tank.alive:
                ai_bullet = enemy_tank.update_ai(self.player, self.war_field.obstacles, self.bullets)
                if ai_bullet:
                    self.bullets.append(ai_bullet)
        
        # Update bullets
        for bullet in self.bullets[:]:
            if not bullet.update():
                self.bullets.remove(bullet)
                continue
            
            # Check bullet collisions with player
            if bullet.owner != self.player:
                dist = math.sqrt((bullet.x - self.player.x)**2 + (bullet.y - self.player.y)**2)
                if dist < self.player.size:
                    self.player.take_damage(bullet.damage)
                    # Record hit for the AI that fired
                    for enemy_tank in self.enemy_tanks:
                        if bullet.owner == enemy_tank:
                            enemy_tank.learning_system.record_hit(bullet.x, bullet.y, True)
                            break
                    self.bullets.remove(bullet)
                    if not self.player.alive:
                        self.state = GameState.GAME_OVER
                        for enemy_tank in self.enemy_tanks:
                            enemy_tank.learn_from_battle()
            else:
                # Check collision with all enemy tanks
                for enemy_tank in self.enemy_tanks:
                    if enemy_tank.alive:
                        dist = math.sqrt((bullet.x - enemy_tank.x)**2 + (bullet.y - enemy_tank.y)**2)
                        if dist < enemy_tank.size:
                            enemy_tank.take_damage(bullet.damage)
                            enemy_tank.learning_system.record_hit(bullet.x, bullet.y, False)
                            self.bullets.remove(bullet)
                            break
                
                # Check if all enemies are defeated
                if all(not enemy.alive for enemy in self.enemy_tanks):
                    self.state = GameState.GAME_OVER
                    for enemy_tank in self.enemy_tanks:
                        enemy_tank.learn_from_battle()
            
            # Check bullet collision with obstacles
            bullet_rect = pygame.Rect(bullet.x - bullet.radius, bullet.y - bullet.radius,
                                    bullet.radius * 2, bullet.radius * 2)
            for obstacle in self.war_field.obstacles:
                if bullet_rect.colliderect(obstacle):
                    if bullet in self.bullets:
                        self.bullets.remove(bullet)
                    break
    
    def draw(self):
        if self.state == GameState.MENU:
            self.draw_menu()
        elif self.state == GameState.LEVEL_SELECT:
            self.draw_level_select()
        elif self.state == GameState.PLAYING or self.state == GameState.PAUSED:
            self.war_field.draw(self.screen)
            
            # Draw player tank
            self.player.draw(self.screen)
            
            # Draw all enemy tanks
            for enemy_tank in self.enemy_tanks:
                enemy_tank.draw(self.screen)
            
            # Draw bullets
            for bullet in self.bullets:
                bullet.draw(self.screen)
            
            # Draw UI
            self.draw_ui()
            
            # Draw pause screen
            if self.state == GameState.PAUSED:
                self.draw_paused()
        elif self.state == GameState.GAME_OVER:
            self.war_field.draw(self.screen)
            self.player.draw(self.screen)
            for enemy_tank in self.enemy_tanks:
                enemy_tank.draw(self.screen)
            for bullet in self.bullets:
                bullet.draw(self.screen)
            self.draw_game_over()
        
        pygame.display.flip()
    
    def draw_ui(self):
        # Current level info
        level = LEVELS[self.current_level - 1]
        level_text = self.small_font.render(f"Level {self.current_level}: {level.name}", True, WHITE)
        self.screen.blit(level_text, (10, 10))
        
        # Player health
        health_text = self.small_font.render(f"Health: {self.player.health}/{self.player.max_health}", True, WHITE)
        self.screen.blit(health_text, (10, 40))
        
        # Enemy count and status
        alive_enemies = sum(1 for enemy in self.enemy_tanks if enemy.alive)
        enemy_text = self.small_font.render(f"Enemies: {alive_enemies}/{len(self.enemy_tanks)}", True, RED)
        self.screen.blit(enemy_text, (10, 70))
        
        # Show health of each enemy
        for i, enemy_tank in enumerate(self.enemy_tanks):
            if enemy_tank.alive:
                enemy_health_text = self.small_font.render(
                    f"Enemy {i+1}: {enemy_tank.health}/{enemy_tank.max_health}", 
                    True, (255, 100, 100)
                )
                self.screen.blit(enemy_health_text, (10, 100 + i * 25))
        
        # AI stats (show average of all enemies)
        total_battles = sum(enemy.learning_system.battle_count for enemy in self.enemy_tanks)
        avg_skill = sum(enemy.skill_level for enemy in self.enemy_tanks) / len(self.enemy_tanks)
        
        stats_text = self.small_font.render(f"Total AI Battles: {total_battles}", True, WHITE)
        self.screen.blit(stats_text, (10, 250))
        
        skill_text = self.small_font.render(f"Avg AI Skill: {int(avg_skill * 100)}%", True, WHITE)
        self.screen.blit(skill_text, (10, 280))
        
        # Controls
        controls = [
            "WASD/Arrows: Move",
            "Mouse: Aim & Shoot",
            "P: Pause",
            "ESC: Menu"
        ]
        for i, control in enumerate(controls):
            control_text = self.small_font.render(control, True, WHITE)
            self.screen.blit(control_text, (SCREEN_WIDTH - 200, 10 + i * 25))
    
    def draw_menu(self):
        self.screen.fill((20, 20, 40))
        
        # Title
        title_text = self.title_font.render("AI TANK SHOOTER", True, WHITE)
        title_rect = title_text.get_rect(center=(SCREEN_WIDTH // 2, 150))
        self.screen.blit(title_text, title_rect)
        
        subtitle_text = self.font.render("Multiple Levels - Learning AI", True, YELLOW)
        subtitle_rect = subtitle_text.get_rect(center=(SCREEN_WIDTH // 2, 220))
        self.screen.blit(subtitle_text, subtitle_rect)
        
        # Menu options
        start_text = self.font.render("Press SPACE to select level", True, WHITE)
        start_rect = start_text.get_rect(center=(SCREEN_WIDTH // 2, 350))
        self.screen.blit(start_text, start_rect)
        
        quick_text = self.font.render("Press 1 for Quick Start (Level 1)", True, GREEN)
        quick_rect = quick_text.get_rect(center=(SCREEN_WIDTH // 2, 400))
        self.screen.blit(quick_text, quick_rect)
        
        quit_text = self.font.render("Press ESC to quit", True, RED)
        quit_rect = quit_text.get_rect(center=(SCREEN_WIDTH // 2, 450))
        self.screen.blit(quit_text, quit_rect)
        
        # Instructions
        instructions = [
            "Defeat the AI to unlock new levels!",
            "AI learns and improves with each battle",
            "Each level has unique maps and challenges"
        ]
        for i, instruction in enumerate(instructions):
            inst_text = self.small_font.render(instruction, True, GRAY)
            inst_rect = inst_text.get_rect(center=(SCREEN_WIDTH // 2, 550 + i * 30))
            self.screen.blit(inst_text, inst_rect)
    
    def draw_level_select(self):
        self.screen.fill((20, 20, 40))
        
        # Title
        title_text = self.title_font.render("SELECT LEVEL", True, WHITE)
        title_rect = title_text.get_rect(center=(SCREEN_WIDTH // 2, 80))
        self.screen.blit(title_text, title_rect)
        
        # Level list
        start_y = 180
        for i, level in enumerate(LEVELS):
            y = start_y + i * 60
            
            # Highlight selected level
            if i + 1 == self.selected_level:
                pygame.draw.rect(self.screen, YELLOW, 
                               (SCREEN_WIDTH//2 - 300, y - 5, 600, 50), 2)
            
            # Level info
            if level.unlocked:
                color = WHITE
                status = "UNLOCKED"
                status_color = GREEN
            else:
                color = GRAY
                status = "LOCKED"
                status_color = RED
            
            level_text = self.font.render(f"Level {level.level_id}: {level.name}", True, color)
            self.screen.blit(level_text, (SCREEN_WIDTH//2 - 280, y))
            
            desc_text = self.small_font.render(level.description, True, color)
            self.screen.blit(desc_text, (SCREEN_WIDTH//2 - 280, y + 25))
            
            status_text = self.small_font.render(status, True, status_color)
            self.screen.blit(status_text, (SCREEN_WIDTH//2 + 200, y + 10))
        
        # Instructions
        inst_text = self.small_font.render("Use UP/DOWN arrows to select, ENTER to play, ESC to go back", True, WHITE)
        inst_rect = inst_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 50))
        self.screen.blit(inst_text, inst_rect)
    
    def draw_game_over(self):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        overlay.set_alpha(128)
        overlay.fill(BLACK)
        self.screen.blit(overlay, (0, 0))
        
        if self.player.alive:
            result_text = "VICTORY!"
            color = GREEN
            result_subtext = "Level Complete!"
        else:
            result_text = "DEFEAT!"
            color = RED
            result_subtext = "Try Again!"
        
        text = self.font.render(result_text, True, color)
        text_rect = text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 80))
        self.screen.blit(text, text_rect)
        
        subtext = self.font.render(result_subtext, True, WHITE)
        subrect = subtext.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 40))
        self.screen.blit(subtext, subrect)
        
        # Level info
        level = LEVELS[self.current_level - 1]
        level_text = self.small_font.render(f"Completed: {level.name}", True, WHITE)
        level_rect = level_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
        self.screen.blit(level_text, level_rect)
        
        # Next level info
        if self.player.alive and self.current_level < len(LEVELS):
            next_text = self.small_font.render("Next Level Unlocked!", True, YELLOW)
            next_rect = next_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 30))
            self.screen.blit(next_text, next_rect)
        
        # Options
        options = [
            "R: Restart Level",
            "SPACE: Level Select",
            "ESC: Main Menu"
        ]
        for i, option in enumerate(options):
            option_text = self.small_font.render(option, True, WHITE)
            option_rect = option_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 80 + i * 30))
            self.screen.blit(option_text, option_rect)
    
    def draw_paused(self):
        pause_text = self.font.render("PAUSED", True, YELLOW)
        pause_rect = pause_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
        self.screen.blit(pause_text, pause_rect)
    
    def run(self):
        running = True
        while running:
            running = self.handle_events()
            self.handle_input()
            self.update()
            self.draw()
            self.clock.tick(FPS)
        
        pygame.quit()

if __name__ == "__main__":
    game = Game()
    game.run()
