"""3つのモジュールをつなぐだけのファイル。ロジックは書かない"""
import pygame
import vision, game, ui

def main():
    ui.init()
    vision.start()
    game.load_questions("questions.json")
    game.load_routes("routes.json")

    clock = pygame.time.Clock()
    running = True

    while running:
        dt = clock.tick(30) / 1000.0        # 前フレームからの経過秒数

        keys = []
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                running = False
            elif e.type == pygame.KEYDOWN:
                if   e.key == pygame.K_ESCAPE: keys.append("ESC")
                elif e.key == pygame.K_RETURN: keys.append("ENTER")
                elif e.key == pygame.K_q:      running = False   # ★開発用の終了キー
                elif pygame.K_1 <= e.key <= pygame.K_4:
                    keys.append(str(e.key - pygame.K_0))

                # ★開発用の操作キー
                elif e.key == pygame.K_LEFT:  keys.append("LEFT")
                elif e.key == pygame.K_RIGHT: keys.append("RIGHT")
                #  ★開発用

        votes = vision.get_votes()          # 見る
        state = game.update(votes, keys, dt) # 考える
        ui.draw(state, votes["frame"])       # 見せる

    vision.stop()
    ui.quit()

if __name__ == "__main__":
    main()