import pygame
import random
import os
import neat

SCREEN_WIDTH, SCREEN_HEIGHT = 9 * 64, 16 * 64
SCREEN_CAPTION = "Flappy Bird With NEAT"
FPS = 60

PLAYER_COLOR = (235, 215, 80)
PLAYER_SIZE = 30
PLAYER_JUMP_SPEED = 200
PLAYER_GRAVITY = 300

PIPE_COLOR = (70, 150, 50)
PIPE_GAP = 200
PIPE_WIDTH = 80

FLOOR_COLOR = (215, 210, 150)
FLOOR_HEIGHT = 150

BG_COLOR = (255, 255, 255)

pygame.font.init()
SCOR_FONT = pygame.font.SysFont("comicsans", 30)
SCOR_IMG = lambda s: SCOR_FONT.render(s, True, (0, 0, 0))
SCORE_POS = pygame.Vector2(SCREEN_WIDTH - 30, 50)

class Bird:
    pos: pygame.Vector2
    vel: float

    is_dead: bool

    def __init__(self, pos: tuple[int, int]):
        self.pos = pygame.Vector2(pos)
        self.vel = 0
        self.is_dead = False

    def rect(self):
        return pygame.Rect(self.pos, pygame.Vector2(PLAYER_SIZE))

    def draw(self, screen: pygame.Surface):
        pygame.draw.rect(screen, PLAYER_COLOR, self.rect())

    def update(self, dt: float, jump: bool):
        self.vel += PLAYER_GRAVITY * dt
        self.pos.y += self.vel * dt

        if jump:
            self.vel = - PLAYER_JUMP_SPEED

new_pipe_height = lambda: random.randint(PIPE_GAP // 4, SCREEN_HEIGHT - FLOOR_HEIGHT - 5 * PIPE_GAP // 4)
class Pipe:
    pos: pygame.Vector2
    scored: bool
    passed: bool

    def __init__(self, pos: tuple[int, int]):
        self.pos = pygame.Vector2(pos)
        self.scored = False
        self.passed = False

    def rect(self):
        return (pygame.rect.Rect(self.pos - (0, SCREEN_HEIGHT), (PIPE_WIDTH, SCREEN_HEIGHT)),
                pygame.rect.Rect(self.pos + (0, PIPE_GAP), (PIPE_WIDTH, SCREEN_HEIGHT)))

    def draw(self, screen: pygame.Surface):
        for r in self.rect(): pygame.draw.rect(screen, PIPE_COLOR, r)

    def update(self, dt: float, speed: float):
        self.pos.x -= speed * dt

    def reset(self, all_pipes: list['Pipe']):
        self.pos.x = max(all_pipes, key=lambda p: p.pos.x).pos.x + SCREEN_WIDTH // 2
        self.pos.y = new_pipe_height()
        self.scored = False
        self.passed = False

def Game(genomes, config):
    pygame.init()
    display = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption(SCREEN_CAPTION)

    clock = pygame.time.Clock()

    smart_birds = [] # ( bird, net, genome )
    for _, genome in genomes:
        bird = Bird((100, (SCREEN_HEIGHT - FLOOR_HEIGHT) // 2))
        net = neat.nn.FeedForwardNetwork.create(genome, config)
        genome.fitness = 0

        smart_birds.append((bird, net, genome))

    pipes = [Pipe(((2 + i) * SCREEN_WIDTH // 2, new_pipe_height()))
             for i in range(3)]
    floor = pygame.rect.Rect((0,SCREEN_HEIGHT - FLOOR_HEIGHT), (SCREEN_WIDTH, FLOOR_HEIGHT))\

    score = 0

    running = True
    while running:
        dt = clock.tick(FPS) / 1000

        alive_birds = [bird for bird in smart_birds if not bird[0].is_dead]
        if len(alive_birds) == 0:
            running = False
            return

        for event in pygame.event.get():
            if event.type == pygame.QUIT or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
                running = False
                pygame.quit()
                quit()

        for pipe in pipes:
            pipe.update(dt, 100)
            if pipe.pos.x + PIPE_WIDTH < 0: pipe.reset(pipes)
            if pipe.pos.x + PIPE_WIDTH < alive_birds[0][0].rect().left: pipe.passed = True
        pipe = min([p for p in pipes if not p.passed], key=lambda p: p.pos.x)

        for bird, net, genome in alive_birds:
            if bird.is_dead: continue
            top, bottom = pipe.rect()
            top, bottom = top.bottom, bottom.top

            output = net.activate((bird.pos.y, top, bottom))
            should_jump = (output[0] > 0.5)
            bird.update(dt, should_jump)

            if (any(bird.rect().colliderect(r) for r in pipe.rect()) or
                    bird.rect().colliderect(floor) or
                    bird.rect().bottom < 0):
                bird.is_dead = True
                genome.fitness -= 1

            genome.fitness += 1 * dt

            if not pipe.scored and bird.rect().right > pipe.rect()[0].right:
                score += 1
                pipe.scored = True
                genome.fitness += 5



        display.fill(BG_COLOR)

        for bird, _, _ in smart_birds:
            if not bird.is_dead: bird.draw(display)
        for pipe in pipes: pipe.draw(display)
        pygame.draw.rect(display, FLOOR_COLOR, floor)
        display.blit(i := SCOR_IMG(f"Score: {score}"), SCORE_POS - (i.get_width(), 0))

        # Update the display
        pygame.display.flip()

    pygame.quit()

def run(config_file):
    config = neat.config.Config(neat.DefaultGenome, neat.DefaultReproduction,
                                neat.DefaultSpeciesSet, neat.DefaultStagnation,
                                config_file)

    population = neat.Population(config)
    population.add_reporter(neat.StdOutReporter(True))
    population.add_reporter(neat.StatisticsReporter())

    winner = population.run(Game, 50)

if __name__ == "__main__":
    local_dir = os.path.dirname(__file__)
    config_path = os.path.join(local_dir, 'config-feedforward.txt')
    run(config_path)
    # Game(None, None)