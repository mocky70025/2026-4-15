import math
import random
import pygame
from config import (
    PLAYER_X, PLAYER_Y, PLAYER_WIDTH, PLAYER_HEIGHT, PLAYER_MAX_HP,
    PUNCH_RANGE, PUNCH_HEIGHT, PUNCH_DURATION_FRAMES, JUMP_DURATION_FRAMES, JUMP_HEIGHT,
    KICK_RANGE, KICK_HEIGHT, KICK_DURATION_FRAMES,
    ENEMY_WIDTH, ENEMY_HEIGHT, ENEMY_SPEED_MIN, ENEMY_SPEED_MAX,
    ENEMY_SPAWN_INTERVAL, ENEMY_SPAWN_INTERVAL_MIN, ENEMY_SPAWN_SCORE_STEP,
    ROCKET_WIDTH, ROCKET_HEIGHT, ROCKET_SPEED, ROCKET_SPAWN_INTERVAL, ROCKET_Y,
    KIMOKIMO_WIDTH, KIMOKIMO_HEIGHT, KIMOKIMO_SPEED_MIN, KIMOKIMO_SPEED_MAX,
    KIMOKIMO_SPAWN_INTERVAL, KIMOKIMO_SWING_ANGLE, KIMOKIMO_SWING_SPEED,
    SCREEN_WIDTH, SCREEN_HEIGHT,
    COLOR_PLAYER, COLOR_PUNCH, COLOR_KICK,
)


class Player:
    def __init__(self):
        self.x = PLAYER_X
        self.y = PLAYER_Y
        self.hp = PLAYER_MAX_HP
        self.state = "idle"
        self.state_timer = 0

    def do_action(self, action):
        if self.state != "idle":
            return
        if action == "punch_right":
            self.state = "punch_right"
            self.state_timer = PUNCH_DURATION_FRAMES
        elif action == "punch_left":
            self.state = "punch_left"
            self.state_timer = PUNCH_DURATION_FRAMES
        elif action == "kick_right":
            self.state = "kick_right"
            self.state_timer = KICK_DURATION_FRAMES
        elif action == "kick_left":
            self.state = "kick_left"
            self.state_timer = KICK_DURATION_FRAMES
        elif action == "jump":
            self.state = "jump"
            self.state_timer = JUMP_DURATION_FRAMES

    def update(self):
        if self.state_timer > 0:
            self.state_timer -= 1
            if self.state_timer == 0:
                self.state = "idle"

    def get_hitbox(self):
        if self.state == "punch_right":
            return pygame.Rect(self.x, self.y - PUNCH_HEIGHT // 2,
                               PUNCH_RANGE, PUNCH_HEIGHT)
        elif self.state == "punch_left":
            return pygame.Rect(self.x - PUNCH_RANGE, self.y - PUNCH_HEIGHT // 2,
                               PUNCH_RANGE, PUNCH_HEIGHT)
        elif self.state == "kick_right":
            return pygame.Rect(self.x, self.y + PLAYER_HEIGHT // 4,
                               KICK_RANGE, KICK_HEIGHT)
        elif self.state == "kick_left":
            return pygame.Rect(self.x - KICK_RANGE, self.y + PLAYER_HEIGHT // 4,
                               KICK_RANGE, KICK_HEIGHT)
        return None

    def get_draw_y(self):
        if self.state == "jump" and self.state_timer > 0:
            half = JUMP_DURATION_FRAMES / 2
            progress = abs(self.state_timer - half) / half
            return self.y - int(JUMP_HEIGHT * (1 - progress))
        return self.y

    def draw(self, screen):
        draw_y = self.get_draw_y()
        body = pygame.Rect(self.x - PLAYER_WIDTH // 2, draw_y - PLAYER_HEIGHT // 2,
                           PLAYER_WIDTH, PLAYER_HEIGHT)
        pygame.draw.rect(screen, COLOR_PLAYER, body)

        hitbox = self.get_hitbox()
        if hitbox:
            color = COLOR_KICK if "kick" in self.state else COLOR_PUNCH
            pygame.draw.rect(screen, color, hitbox)

    def take_damage(self):
        self.hp -= 1

    def is_dead(self):
        return self.hp <= 0

    def reset(self):
        self.hp = PLAYER_MAX_HP
        self.state = "idle"
        self.state_timer = 0


class Enemy:
    def __init__(self, from_left, sprite_img=None):
        self.from_left = from_left
        self.direction = 1 if from_left else -1
        self.speed = random.randint(ENEMY_SPEED_MIN, ENEMY_SPEED_MAX)
        self.x = -ENEMY_WIDTH if from_left else SCREEN_WIDTH + ENEMY_WIDTH
        self.y = PLAYER_Y
        self.alive = True
        self.reached_player = False
        self.sprite = sprite_img
        if self.sprite:
            self.sprite = pygame.transform.scale(self.sprite, (ENEMY_WIDTH, ENEMY_HEIGHT))
            if not from_left:
                self.sprite = pygame.transform.flip(self.sprite, True, False)

    def update(self):
        self.x += self.speed * self.direction
        if self.from_left and self.x >= PLAYER_X:
            self.reached_player = True
        elif not self.from_left and self.x <= PLAYER_X:
            self.reached_player = True

    def get_rect(self):
        return pygame.Rect(self.x - ENEMY_WIDTH // 2, self.y - ENEMY_HEIGHT // 2,
                           ENEMY_WIDTH, ENEMY_HEIGHT)

    def draw(self, screen):
        if self.sprite:
            rect = self.get_rect()
            screen.blit(self.sprite, rect.topleft)
        else:
            color = (50, 180, 80) if self.from_left else (220, 140, 30)
            pygame.draw.rect(screen, color, self.get_rect())


class EnemySpawner:
    def __init__(self):
        self.timer = ENEMY_SPAWN_INTERVAL
        self.interval = ENEMY_SPAWN_INTERVAL

    def update(self, score, enemies, sprite_img=None):
        reduction = (score // ENEMY_SPAWN_SCORE_STEP) * 3
        self.interval = max(ENEMY_SPAWN_INTERVAL_MIN,
                            ENEMY_SPAWN_INTERVAL - reduction)
        self.timer -= 1
        if self.timer <= 0:
            self.timer = self.interval
            from_left = random.choice([True, False])
            enemies.append(Enemy(from_left, sprite_img))

    def reset(self):
        self.timer = ENEMY_SPAWN_INTERVAL
        self.interval = ENEMY_SPAWN_INTERVAL


class RocketEnemy:
    def __init__(self, from_left, sprite_img=None):
        self.from_left = from_left
        self.direction = 1 if from_left else -1
        self.speed = ROCKET_SPEED
        self.x = -ROCKET_WIDTH if from_left else SCREEN_WIDTH + ROCKET_WIDTH
        self.y = ROCKET_Y
        self.alive = True
        self.passed = False
        self.sprite = sprite_img
        if self.sprite:
            self.sprite = pygame.transform.scale(self.sprite, (ROCKET_WIDTH, ROCKET_HEIGHT))
            if from_left:
                self.sprite = pygame.transform.flip(self.sprite, True, False)

    def update(self):
        self.x += self.speed * self.direction
        # Mark as passed once it goes off the other side
        if self.from_left and self.x > SCREEN_WIDTH + ROCKET_WIDTH:
            self.passed = True
        elif not self.from_left and self.x < -ROCKET_WIDTH:
            self.passed = True

    def get_rect(self):
        return pygame.Rect(self.x - ROCKET_WIDTH // 2, self.y - ROCKET_HEIGHT // 2,
                           ROCKET_WIDTH, ROCKET_HEIGHT)

    def draw(self, screen):
        if self.sprite:
            rect = self.get_rect()
            screen.blit(self.sprite, rect.topleft)
        else:
            pygame.draw.rect(screen, (255, 80, 80), self.get_rect())


class RocketSpawner:
    def __init__(self):
        self.timer = ROCKET_SPAWN_INTERVAL

    def update(self, rockets, sprite_img=None):
        self.timer -= 1
        if self.timer <= 0:
            self.timer = ROCKET_SPAWN_INTERVAL
            from_left = random.choice([True, False])
            rockets.append(RocketEnemy(from_left, sprite_img))

    def reset(self):
        self.timer = ROCKET_SPAWN_INTERVAL


class KimoKimoEnemy:
    def __init__(self, from_left, sprite_img=None):
        self.from_left = from_left
        self.direction = 1 if from_left else -1
        self.speed = random.randint(KIMOKIMO_SPEED_MIN, KIMOKIMO_SPEED_MAX)
        self.x = -KIMOKIMO_WIDTH if from_left else SCREEN_WIDTH + KIMOKIMO_WIDTH
        self.y = PLAYER_Y
        self.alive = True
        self.reached_player = False
        self.frame_count = 0
        self.base_sprite = None
        if sprite_img:
            self.base_sprite = pygame.transform.scale(sprite_img, (KIMOKIMO_WIDTH, KIMOKIMO_HEIGHT))
            if not from_left:
                self.base_sprite = pygame.transform.flip(self.base_sprite, True, False)

    def update(self):
        self.x += self.speed * self.direction
        self.frame_count += 1
        if self.from_left and self.x >= PLAYER_X:
            self.reached_player = True
        elif not self.from_left and self.x <= PLAYER_X:
            self.reached_player = True

    def _get_angle(self):
        cycle = math.sin(self.frame_count / KIMOKIMO_SWING_SPEED)
        return cycle * KIMOKIMO_SWING_ANGLE

    def get_rect(self):
        return pygame.Rect(self.x - KIMOKIMO_WIDTH // 2, self.y - KIMOKIMO_HEIGHT // 2,
                           KIMOKIMO_WIDTH, KIMOKIMO_HEIGHT)

    def draw(self, screen):
        angle = self._get_angle()
        if self.base_sprite:
            rotated = pygame.transform.rotate(self.base_sprite, angle)
            rect = rotated.get_rect(center=(self.x, self.y))
            screen.blit(rotated, rect.topleft)
        else:
            surf = pygame.Surface((KIMOKIMO_WIDTH, KIMOKIMO_HEIGHT), pygame.SRCALPHA)
            pygame.draw.rect(surf, (180, 0, 180), (0, 0, KIMOKIMO_WIDTH, KIMOKIMO_HEIGHT))
            rotated = pygame.transform.rotate(surf, angle)
            rect = rotated.get_rect(center=(self.x, self.y))
            screen.blit(rotated, rect.topleft)


class KimoKimoSpawner:
    def __init__(self):
        self.timer = KIMOKIMO_SPAWN_INTERVAL

    def update(self, kimokimos, sprite_img=None):
        self.timer -= 1
        if self.timer <= 0:
            self.timer = KIMOKIMO_SPAWN_INTERVAL
            from_left = random.choice([True, False])
            kimokimos.append(KimoKimoEnemy(from_left, sprite_img))

    def reset(self):
        self.timer = KIMOKIMO_SPAWN_INTERVAL
