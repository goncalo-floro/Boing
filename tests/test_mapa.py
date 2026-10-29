import unittest

from game.core.mapa import ler_mapa
from game.core.jogo import Jogo, WORLD_HEIGHT, WORLD_WIDTH
from game.entities.plataforma import PLAYER_COLORS, Plataforma


class LerMapaTests(unittest.TestCase):
    def test_creates_platform_with_position_and_player_mask(self) -> None:
        platforms = ler_mapa(
            ((0, 3), (8, 0)),
            80,
            60,
            deslocamento_y=10,
            margem_plataforma=5,
        )

        self.assertEqual(len(platforms), 2)
        self.assertEqual(
            [(p.x, p.y, p.width, p.player_mask) for p in platforms],
            [(85, 10, 70, 3), (5, 70, 70, 8)],
        )

    def test_rejects_masks_outside_four_bits(self) -> None:
        for value in (-1, 16, 1.0):
            with self.subTest(value=value), self.assertRaises(ValueError):
                ler_mapa(((value,),), 80, 60)

    def test_rejects_rows_with_different_widths(self) -> None:
        with self.assertRaises(ValueError):
            ler_mapa(((1, 0), (1,)), 80, 60)


class JogoTests(unittest.TestCase):
    def test_left_side_is_an_invisible_wall(self) -> None:
        jogo = Jogo()
        jogo.ball.x = 0

        jogo.update(0)

        self.assertEqual(jogo.ball.x, jogo.ball.radius)

    def test_reaching_right_side_wins(self) -> None:
        jogo = Jogo()
        jogo.ball.x = WORLD_WIDTH - jogo.ball.radius
        jogo.balls[1].dead = True

        jogo.update(0)

        self.assertTrue(jogo.won)

    def test_falling_below_map_loses(self) -> None:
        jogo = Jogo()
        jogo.ball.y = WORLD_HEIGHT + jogo.ball.radius + 1

        jogo.update(0)

        self.assertTrue(jogo.ball.dead)

    def test_touching_shared_platform_removes_only_touching_player(self) -> None:
        jogo = Jogo()
        common_platform = next(
            platform for platform in jogo.platforms if platform.player_mask == 3
        )
        ball = jogo.balls[0]
        ball.x = common_platform.x + common_platform.width / 2
        ball.y = common_platform.y - ball.radius - 1
        ball.velocity_y = 100
        jogo.balls[1].dead = True

        jogo.update(0.02)

        self.assertLess(ball.velocity_y, 0)
        self.assertEqual(common_platform.player_mask, 2)
        self.assertFalse(common_platform.destroyed)

    def test_both_players_touching_shared_platform_remove_both_bits(self) -> None:
        jogo = Jogo()
        common_platform = next(
            platform for platform in jogo.platforms if platform.player_mask == 3
        )
        for ball in jogo.balls:
            ball.x = common_platform.x + common_platform.width / 2
            ball.y = common_platform.y - ball.radius - 1
            ball.velocity_y = 100

        jogo.update(0.02)

        self.assertTrue(all(ball.velocity_y < 0 for ball in jogo.balls))
        self.assertEqual(common_platform.player_mask, 0)
        self.assertTrue(common_platform.destroyed)

    def test_broken_platform_cannot_bounce_a_player_again(self) -> None:
        jogo = Jogo()
        platform = next(
            platform for platform in jogo.platforms if platform.player_mask == 3
        )
        platform.destroyed = True
        jogo.balls[0].dead = True
        ball = jogo.balls[1]
        ball.x = platform.x + platform.width / 2
        ball.y = platform.y - ball.radius - 1
        ball.velocity_y = 100

        jogo.update(0.02)

        self.assertGreater(ball.velocity_y, 0)

    def test_player_two_falls_through_player_one_platform(self) -> None:
        jogo = Jogo()
        platform = Plataforma(200, 300, 70, player_mask=1)
        jogo.platforms.append(platform)
        ball = jogo.balls[1]
        ball.x = platform.x + platform.width / 2
        ball.y = platform.y - ball.radius - 1
        ball.velocity_y = 100

        jogo.update(0.02)

        self.assertGreater(ball.velocity_y, 0)

    def test_game_starts_with_two_players(self) -> None:
        jogo = Jogo()

        self.assertEqual(len(jogo.balls), 2)

    def test_player_colors_match_platform_colors(self) -> None:
        jogo = Jogo()

        for player, ball in enumerate(jogo.balls):
            player_bit = 1 << player
            self.assertEqual(ball.color, PLAYER_COLORS[player])
            self.assertTrue(
                any(
                    platform.player_mask & player_bit
                    for platform in jogo.platforms
                )
            )


if __name__ == "__main__":
    unittest.main()
