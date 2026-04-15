import sys
import os
import pygame
import numpy as np
from config import (
    SCREEN_WIDTH, SCREEN_HEIGHT, FPS,
    COLOR_BG, COLOR_TEXT, COLOR_HP, PLAYER_MAX_HP,
)
from pose_detector import PoseDetector
from game_objects import Player, EnemySpawner, KimoKimoSpawner

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))


def load_enemy_sprite():
    path = os.path.join(SCRIPT_DIR, "sui.png")
    if os.path.exists(path):
        return pygame.image.load(path).convert_alpha()
    return None



def load_kimokimo_sprite():
    path = os.path.join(SCRIPT_DIR, "kimokimoSuiEnemy.png")
    if os.path.exists(path):
        return pygame.image.load(path).convert_alpha()
    return None


def load_sounds():
    sounds = {}
    files = {
        "punch": "戦闘 効果音 軽いパンチ2.mp3",
        "kick": "戦闘 効果音 重いキック.mp3",
        "jump": "戦闘 効果音.mp3",
        "gameover": "gameover.mp3",
    }
    for key, filename in files.items():
        path = os.path.join(SCRIPT_DIR, filename)
        if os.path.exists(path):
            sounds[key] = pygame.mixer.Sound(path)
    return sounds


def main():
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Iron Snout - MediaPipe")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont(None, 48)
    small_font = pygame.font.SysFont(None, 32)

    pygame.mixer.init()
    detector = PoseDetector()
    enemy_sprite = load_enemy_sprite()
    kimokimo_sprite = load_kimokimo_sprite()
    sounds = load_sounds()

    # Guide box for person to stand in (centered, upper body area)
    GUIDE_W, GUIDE_H = 280, 400
    guide_rect = pygame.Rect(
        SCREEN_WIDTH // 2 - GUIDE_W // 2,
        SCREEN_HEIGHT // 2 - GUIDE_H // 2 - 20,
        GUIDE_W, GUIDE_H,
    )
    COLOR_GUIDE = (0, 255, 200)
    COLOR_GUIDE_OK = (0, 255, 100)

    state = "playing"
    player = Player()
    enemies = []
    kimokimos = []
    spawner = EnemySpawner()
    kimokimo_spawner = KimoKimoSpawner()
    score = 0
    jump_count = 0
    camera_surface = None
    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                if state == "gameover" and event.key == pygame.K_SPACE:
                    state = "playing"
                    player.reset()
                    enemies.clear()
                    kimokimos.clear()
                    spawner.reset()
                    kimokimo_spawner.reset()
                    score = 0
                    jump_count = 0

        # Pose detection + camera frame
        result = detector.get_action_and_frame()
        if result[1] is not None:
            action, rgb, has_pose, _landmarks = result
            # Convert RGB numpy array to pygame surface
            frame_surface = pygame.surfarray.make_surface(
                np.transpose(rgb, (1, 0, 2))
            )
            camera_surface = pygame.transform.scale(
                frame_surface, (SCREEN_WIDTH, SCREEN_HEIGHT)
            )
        else:
            action, has_pose = None, False

        if state == "playing" and action:
            player.do_action(action)
            if "punch" in action and "punch" in sounds:
                sounds["punch"].play()
            elif "kick" in action and "kick" in sounds:
                sounds["kick"].play()
            elif action == "jump" and "jump" in sounds:
                sounds["jump"].play()
            if action == "jump":
                jump_count += 1
                if jump_count >= 10:
                    jump_count = 0
                    if player.hp < PLAYER_MAX_HP:
                        player.hp += 1

        if state == "playing":
            player.update()
            spawner.update(score, enemies, enemy_sprite)
            kimokimo_spawner.update(kimokimos, kimokimo_sprite)

            hitbox = player.get_hitbox()
            for enemy in enemies:
                enemy.update()

            to_remove = []
            for i, enemy in enumerate(enemies):
                if hitbox and hitbox.colliderect(enemy.get_rect()):
                    to_remove.append(i)
                    score += 10
                elif enemy.reached_player:
                    to_remove.append(i)
                    player.take_damage()

            for i in sorted(to_remove, reverse=True):
                enemies.pop(i)

            # KimoKimo enemies: defeatable, fast, swaying
            for kimo in kimokimos:
                kimo.update()
            kimo_remove = []
            for i, kimo in enumerate(kimokimos):
                if hitbox and hitbox.colliderect(kimo.get_rect()):
                    kimo_remove.append(i)
                    score += 20
                elif kimo.reached_player:
                    kimo_remove.append(i)
                    player.take_damage()
            for i in sorted(kimo_remove, reverse=True):
                kimokimos.pop(i)

            if player.is_dead():
                state = "gameover"
                if "gameover" in sounds:
                    sounds["gameover"].play()

        # Draw - camera background
        if camera_surface:
            screen.blit(camera_surface, (0, 0))
        else:
            screen.fill(COLOR_BG)

        # Guide rectangle
        guide_color = COLOR_GUIDE_OK if has_pose else COLOR_GUIDE
        pygame.draw.rect(screen, guide_color, guide_rect, 3)
        if not has_pose:
            guide_text = small_font.render("Stand here", True, COLOR_GUIDE)
            screen.blit(guide_text, (
                guide_rect.centerx - guide_text.get_width() // 2,
                guide_rect.bottom + 8,
            ))

        if state == "playing":
            for enemy in enemies:
                enemy.draw(screen)
            for kimo in kimokimos:
                kimo.draw(screen)
            player.draw(screen)
            # Draw hitbox only
            hitbox = player.get_hitbox()
            if hitbox:
                color = (255, 160, 0) if "kick" in player.state else (220, 60, 60)
                pygame.draw.rect(screen, color, hitbox)

            # Score (with shadow for readability on camera bg)
            score_text = f"SCORE: {score}"
            shadow = font.render(score_text, True, (0, 0, 0))
            score_surf = font.render(score_text, True, COLOR_TEXT)
            screen.blit(shadow, (SCREEN_WIDTH // 2 - score_surf.get_width() // 2 + 2, 22))
            screen.blit(score_surf, (SCREEN_WIDTH // 2 - score_surf.get_width() // 2, 20))

            # HP
            for i in range(PLAYER_MAX_HP):
                color = COLOR_HP if i < player.hp else (80, 80, 80)
                pygame.draw.circle(screen, color, (30 + i * 35, 30), 12)
                pygame.draw.circle(screen, (0, 0, 0), (30 + i * 35, 30), 12, 2)

        elif state == "gameover":
            # Semi-transparent overlay
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 150))
            screen.blit(overlay, (0, 0))

            go_surf = font.render("GAME OVER", True, COLOR_HP)
            screen.blit(go_surf, (SCREEN_WIDTH // 2 - go_surf.get_width() // 2,
                                  SCREEN_HEIGHT // 2 - 40))
            score_surf = font.render(f"SCORE: {score}", True, COLOR_TEXT)
            screen.blit(score_surf, (SCREEN_WIDTH // 2 - score_surf.get_width() // 2,
                                     SCREEN_HEIGHT // 2 + 10))
            restart_surf = small_font.render("Press SPACE to restart", True, COLOR_TEXT)
            screen.blit(restart_surf, (SCREEN_WIDTH // 2 - restart_surf.get_width() // 2,
                                       SCREEN_HEIGHT // 2 + 60))

        pygame.display.flip()
        clock.tick(FPS)

    detector.release()
    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
