import pygame as pg
import sys
import json

# --- КОНСТАНТИ ---
WIDTH, HEIGHT = 1000, 600
FPS = 60
MENU, PLAYING, INTERMISSION, FINISH, GAMEOVER = 0, 1, 2, 3, 4


class Player(pg.sprite.Sprite):
    def __init__(self, game):
        super().__init__()
        self.game = game
        try:
            self.raw_image = pg.image.load('images/free-png.ru-50.png').convert_alpha()
            self.image = pg.transform.scale(self.raw_image, (50, 50))
            self.image_loaded = True
        except:
            self.image = pg.Surface((50, 50))
            self.image.fill((255, 0, 0))
            self.image_loaded = False

        self.rect = self.image.get_rect()
        self.pos = pg.math.Vector2(100, HEIGHT - 110)
        self.vel = pg.math.Vector2(0, 0)
        self.acc = pg.math.Vector2(0, 0)
        self.on_ground = False
        self.looking_right = True
        self.is_walking_sound_playing = False
        self.hp = 3

        self.speed_multiplier = 0.7
        self.jump_power = -15.5
        self.bonus_timer = 0

    def update(self, platforms, enemies):
        self.acc = pg.math.Vector2(0, 0.8)

        if self.bonus_timer > 0:
            self.bonus_timer -= 1
            if self.bonus_timer == 0:
                self.speed_multiplier = 0.7
                self.jump_power = -15.5

        keys = pg.key.get_pressed()
        moving = False
        if keys[pg.K_LEFT]:
            self.acc.x = -self.speed_multiplier
            self.looking_right = False
            moving = True
        elif keys[pg.K_RIGHT]:
            self.acc.x = self.speed_multiplier
            self.looking_right = True
            moving = True

        if moving and self.on_ground:
            if not self.is_walking_sound_playing:
                self.game.play_sound('walk', loops=-1)
                self.is_walking_sound_playing = True
        else:
            if self.is_walking_sound_playing:
                self.game.stop_sound('walk')
                self.is_walking_sound_playing = False

        if self.image_loaded:
            scaled = pg.transform.scale(self.raw_image, (50, 50))
            self.image = pg.transform.flip(scaled, not self.looking_right, False)

        self.acc.x += self.vel.x * -0.12
        self.vel += self.acc
        self.pos += self.vel + 0.5 * self.acc

        self.rect.x = self.pos.x
        for plat in platforms:
            if self.rect.colliderect(plat.rect):
                if self.vel.x > 0:
                    self.rect.right = plat.rect.left
                elif self.vel.x < 0:
                    self.rect.left = plat.rect.right
                self.pos.x = self.rect.x

        self.rect.y = self.pos.y
        self.on_ground = False
        for plat in platforms:
            if self.rect.colliderect(plat.rect):
                if self.vel.y > 0:
                    self.rect.bottom = plat.rect.top
                    self.vel.y = 0
                    self.on_ground = True
                elif self.vel.y < 0:
                    self.rect.top = plat.rect.bottom
                    self.vel.y = 0
                self.pos.y = self.rect.y

        hits = pg.sprite.spritecollide(self, enemies, False)
        for enemy in hits:
            if self.vel.y > 0 and self.rect.bottom < enemy.rect.centery + 10:
                self.game.create_explosion(enemy.rect.centerx, enemy.rect.centery)
                enemy.kill()
                self.vel.y = -12
            else:
                self.hp -= 1
                if self.hp <= 0:
                    self.game.trigger_gameover()
                else:
                    self.pos.x -= 50 if self.looking_right else -50
                    self.rect.x = self.pos.x
                    enemy.kill()

        bonus_hits = pg.sprite.spritecollide(self, self.game.bonus_blocks, True)
        for block in bonus_hits:
            self.game.create_explosion(block.rect.centerx, block.rect.centery)
            self.speed_multiplier = 1.2
            self.jump_power = -22.0
            self.bonus_timer = 15 * FPS


class BonusBlock(pg.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        try:
            img = pg.image.load('images/golden_art-question-mark-8127954.png').convert_alpha()
            self.image = pg.transform.scale(img, (40, 40))
        except:
            self.image = pg.Surface((40, 40))
            self.image.fill((255, 215, 0))
        self.rect = self.image.get_rect(topleft=(x, y))


class SimpleEnemy(pg.sprite.Sprite):
    def __init__(self, x, y, walk_range=100):
        super().__init__()
        try:
            img = pg.image.load('images/pngfind.com-goomba-png-2788627.png').convert_alpha()
            self.image = pg.transform.scale(img, (45, 45))
        except:
            self.image = pg.Surface((45, 45))
            self.image.fill((200, 0, 0))
        self.rect = self.image.get_rect(topleft=(x, y))
        self.vx = 2
        self.start_x = x
        self.walk_range = walk_range

    def update(self):
        self.rect.x += self.vx
        if self.rect.x > self.start_x + self.walk_range or self.rect.x < self.start_x:
            self.vx *= -1


class Explosion(pg.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        try:
            img = pg.image.load('images/Взрыв пиксель арт.jpg').convert()
            self.image = pg.transform.scale(img, (70, 70))
            self.image.set_colorkey((255, 255, 255))
        except:
            self.image = pg.Surface((60, 60))
            self.image.fill((255, 100, 0))
        self.rect = self.image.get_rect(center=(x, y))
        self.timer = 12

    def update(self):
        self.timer -= 1
        if self.timer <= 0: self.kill()


class Platform(pg.sprite.Sprite):
    def __init__(self, x, y, w, h):
        super().__init__()
        self.image = pg.Surface((w, h))
        self.image.fill((139, 69, 19))
        grass_height = 10
        if h > grass_height: pg.draw.rect(self.image, (34, 177, 76), (0, 0, w, grass_height))
        self.rect = self.image.get_rect(topleft=(x, y))


class Game:
    def __init__(self):
        pg.init()
        pg.mixer.init()
        self.screen = pg.display.set_mode((WIDTH, HEIGHT))
        pg.display.set_caption("Mario Game - Level System")
        self.clock = pg.time.Clock()
        self.level_width = 3000
        try:
            with open('levels.json', 'r') as f:
                self.levels_data = json.load(f)
        except:
            self.levels_data = []
        self.current_level_index = 0
        self.sounds = {'walk': None, 'jump': None, 'boom': None, 'win': None, 'gameover': None}
        # Завантаження звуків (переконайтеся, що шляхи правильні)
        self.reset_game()

    def play_sound(self, name, loops=0):
        if self.sounds.get(name): self.sounds[name].play(loops=loops)

    def stop_sound(self, name):
        if self.sounds.get(name): self.sounds[name].stop()

    def trigger_gameover(self):
        if self.state != GAMEOVER:
            self.stop_sound('walk')
            self.play_sound('gameover')
            self.state = GAMEOVER

    def reset_game(self):
        self.state = MENU
        self.camera_scroll = 0
        self.all_sprites = pg.sprite.Group()
        self.platforms = pg.sprite.Group()
        self.enemies = pg.sprite.Group()
        self.explosions = pg.sprite.Group()
        self.bonus_blocks = pg.sprite.Group()

        self.player = Player(self)
        self.all_sprites.add(self.player)

        if not self.levels_data:
            ground = Platform(0, HEIGHT - 50, self.level_width, 50)
            self.platforms.add(ground);
            self.all_sprites.add(ground)
            return

        level = self.levels_data[self.current_level_index]
        self.level_width = level.get("level_width", 3000)

        ground = Platform(0, HEIGHT - 50, self.level_width, 50)
        self.platforms.add(ground);
        self.all_sprites.add(ground)

        for x in level.get("ground_enemies", []):
            en = SimpleEnemy(x, HEIGHT - 95, walk_range=150)
            self.enemies.add(en);
            self.all_sprites.add(en)

        for plat in level.get("platforms", []):
            p = Platform(plat["x"], plat["y"], plat["w"], plat["h"])
            self.platforms.add(p);
            self.all_sprites.add(p)
            if plat.get("has_enemy"):
                en = SimpleEnemy(plat["x"] + 10, plat["y"] - 45, walk_range=plat["w"] - 50)
                self.enemies.add(en);
                self.all_sprites.add(en)
                bonus = BonusBlock(plat["x"] + (plat["w"] // 2) - 20, plat["y"] - 90)
                self.bonus_blocks.add(bonus);
                self.all_sprites.add(bonus)

    def create_explosion(self, x, y):
        self.play_sound('boom')
        boom = Explosion(x, y)
        self.explosions.add(boom);
        self.all_sprites.add(boom)

    def draw_text(self, text, size, color, x, y):
        font = pg.font.SysFont("Verdana", size, bold=True)
        render = font.render(text, True, color)
        self.screen.blit(render, render.get_rect(center=(x, y)))

    def run(self):
        while True:
            self.events()
            self.update()
            self.draw()
            self.clock.tick(FPS)

    def events(self):
        for event in pg.event.get():
            if event.type == pg.QUIT: pg.quit(); sys.exit()
            if event.type == pg.MOUSEBUTTONDOWN and self.state == MENU: self.state = PLAYING
            if event.type == pg.KEYDOWN:
                if event.key == pg.K_SPACE and self.state == PLAYING and self.player.on_ground:
                    self.player.vel.y = self.player.jump_power;
                    self.play_sound('jump')
                if event.key == pg.K_SPACE and self.state == INTERMISSION:
                    self.current_level_index += 1
                    self.reset_game()
                    self.state = PLAYING
                if event.key == pg.K_r:
                    if self.state == GAMEOVER:
                        self.reset_game(); self.state = PLAYING
                    elif self.state == FINISH:
                        self.current_level_index = 0; self.reset_game(); self.state = PLAYING

    def update(self):
        if self.state == PLAYING:
            self.player.update(self.platforms, self.enemies)
            self.enemies.update()
            self.explosions.update()
            target = self.player.pos.x - WIDTH // 4
            self.camera_scroll += (target - self.camera_scroll) * 0.1
            self.camera_scroll = max(0, min(self.camera_scroll, self.level_width - WIDTH))

            if self.player.pos.x >= self.level_width - 80:
                self.stop_sound('walk');
                self.play_sound('win')
                self.state = INTERMISSION if self.current_level_index + 1 < len(self.levels_data) else FINISH

    def draw(self):
        self.screen.fill((107, 140, 255))

        if self.state == MENU:
            self.draw_text("SUPER MARIO", 60, (255, 255, 255), WIDTH // 2, HEIGHT // 3)
            self.draw_text("Click to Start", 30, (255, 255, 255), WIDTH // 2, HEIGHT // 2)

        elif self.state == PLAYING:
            for s in self.all_sprites: self.screen.blit(s.image, (s.rect.x - self.camera_scroll, s.rect.y))
            self.draw_text(f"HP: {self.player.hp}", 30, (255, 0, 0), 60, 30)
            if self.player.bonus_timer > 0:
                self.draw_text(f"SUPER: {int(self.player.bonus_timer / FPS) + 1}s", 24, (255, 69, 0), WIDTH // 2, 40)

        elif self.state == INTERMISSION:
            self.screen.fill((40, 60, 150))
            self.draw_text(f"LEVEL {self.current_level_index + 1} COMPLETED!", 50, (255, 215, 0), WIDTH // 2,
                           HEIGHT // 3)
            self.draw_text("Press SPACE to continue", 30, (255, 255, 255), WIDTH // 2, HEIGHT // 2)

        elif self.state == FINISH:
            self.screen.fill((34, 139, 34))
            self.draw_text("YOU WIN ALL LEVELS!", 60, (255, 255, 255), WIDTH // 2, HEIGHT // 2)
            self.draw_text("Press R to restart from level 1", 30, (255, 255, 255), WIDTH // 2, HEIGHT // 2 + 80)

        elif self.state == GAMEOVER:
            self.screen.fill((150, 0, 0))
            self.draw_text("GAME OVER", 80, (255, 255, 255), WIDTH // 2, HEIGHT // 2)
            self.draw_text("Press R to Restart", 30, (255, 255, 255), WIDTH // 2, HEIGHT // 2 + 100)

        pg.display.flip()


Game().run()