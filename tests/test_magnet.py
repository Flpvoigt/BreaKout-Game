"""Regressao do power-up de ima (G): o pedido real foi 'em vez de atrair a
bola facilitando o player a nao deixar cair, ele so congela a bola na
raquete ate lancar de novo, e se deixar cair perde do mesmo jeito'. A logica
mora dentro da closure de game.py (principal()), entao e reproduzida aqui
1:1 - ver os comentarios ao lado de MAGNET_PULL_SPEED/MAGNET_PULL_RANGE la."""
import pygame
import pytest

pygame.init()

from entities import Paddle, Ball
from constants import MAGNET_PULL_RANGE, MAGNET_PULL_SPEED, MAGNET_CATCH_MARGIN


def passo_colisao(b, paddle, magnet_ativo):
    """Copia exata de game.py: puxao (se ativo) + colisao com margem ampliada."""
    b.atualizar()
    if magnet_ativo and b.vy > 0 and b.y > paddle.y - MAGNET_PULL_RANGE:
        centro = paddle.x + paddle.width / 2
        dist = centro - b.x
        b.x += max(-MAGNET_PULL_SPEED, min(MAGNET_PULL_SPEED, dist))
    catch_rect = paddle.retangulo()
    if magnet_ativo:
        catch_rect = catch_rect.inflate(MAGNET_CATCH_MARGIN * 2, 0)
    colidiu = b.retangulo().colliderect(catch_rect) and b.vy > 0
    if colidiu:
        b.vy *= -1
    return colidiu


def _cair_ou_pegar(offset, vx_inicial, magnet_ativo, altura_queda=300, n_frames=250):
    paddle = Paddle()
    b = Ball()
    b.stuck = False
    b.vx, b.vy = vx_inicial, 3.0
    b.x = paddle.x + paddle.width / 2 + offset
    b.y = paddle.y - altura_queda
    for _ in range(n_frames):
        if passo_colisao(b, paddle, magnet_ativo):
            return True, b
        if b.y - b.radius > 600:
            return False, b
    return False, b


def test_sem_ima_um_desvio_de_120px_realmente_cai():
    """Baseline: confirma que o cenario abaixo e mesmo uma perda sem o power-up."""
    pegou, _ = _cair_ou_pegar(offset=120, vx_inicial=0.01, magnet_ativo=False)
    assert not pegou


def test_ima_resgata_um_desvio_que_sem_ele_seria_perda():
    """Regressao do bug real: o ima tem que efetivamente ajudar a nao perder
    a bola, nao so mudar o que acontece num toque que ja ia ocorrer."""
    pegou, _ = _cair_ou_pegar(offset=120, vx_inicial=0.01, magnet_ativo=True)
    assert pegou


def test_bola_resgatada_pelo_ima_nao_fica_congelada():
    """Regressao do bug real: a bola tem que quicar de volta automaticamente,
    nao travar esperando o jogador apertar uma tecla de novo."""
    pegou, b = _cair_ou_pegar(offset=120, vx_inicial=0.01, magnet_ativo=True)
    assert pegou
    assert b.stuck is False
    assert b.vy < 0  # ja quicou de volta pra cima


def test_margem_de_captura_so_aumenta_com_ima_ativo():
    paddle = Paddle()
    normal = paddle.retangulo()
    com_ima = normal.inflate(MAGNET_CATCH_MARGIN * 2, 0)
    assert com_ima.width > normal.width
    assert com_ima.height == normal.height


@pytest.mark.parametrize("offset_inicial", [30, 100, 200, 300])
def test_puxao_nunca_ultrapassa_o_centro_da_raquete(offset_inicial):
    """O passo e sempre no minimo entre a velocidade maxima e a distancia
    restante - nunca deveria 'passar reto' pro outro lado do centro."""
    paddle = Paddle()
    b = Ball()
    b.stuck = False
    b.vx, b.vy = 0.01, 3.0
    b.x = paddle.x + paddle.width / 2 + offset_inicial
    b.y = paddle.y - MAGNET_PULL_RANGE + 1  # ja dentro da faixa de atracao
    centro = paddle.x + paddle.width / 2
    dist_antes = b.x - centro
    for _ in range(5):
        dist = centro - b.x
        passo = max(-MAGNET_PULL_SPEED, min(MAGNET_PULL_SPEED, dist))
        b.x += passo
        dist_depois = b.x - centro
        assert abs(dist_depois) <= abs(dist_antes) + 1e-9, "o puxao afastou a bola do centro"
        dist_antes = dist_depois
