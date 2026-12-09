import math
import unittest

import numpy as np

from codigo.espectrometro_x98_v3 import ALTURA_MAX, AnaliseEspectral, autoteste


class TesteEspectro(unittest.TestCase):
    def setUp(self):
        self.ana = AnaliseEspectral(48000, canais=1)
        self.tempo = np.arange(self.ana.nfft) / self.ana.fs

    def test_grade_e_perfil_do_artigo(self):
        ana = self.ana
        self.assertEqual((ana.nfft, ana.hop), (8192, 1600))
        self.assertEqual((ana.fs / ana.hop, ana.fs / ana.nfft), (30, 5.859375))
        self.assertEqual(ana.centros.size, 19)
        np.testing.assert_array_equal(ana.centros[[0, -1]], [40, 12000])
        np.testing.assert_allclose(np.diff(np.log(ana.centros)), np.log(300) / 18)
        self.assertEqual((ana.perfil.ataque, ana.perfil.queda, ana.perfil.dinamica_db),
                         (0.045, 0.160, 38.0))

    def test_tom_440_hz(self):
        ana = self.ana
        alturas = ana.analisar(0.20 * np.sin(2 * np.pi * 440 * self.tempo))
        pico = int(np.argmax(ana.potencia_espectral()))
        self.assertEqual(pico, 75)
        self.assertEqual(ana.frequencias[pico], 439.453125)
        np.testing.assert_allclose(ana.centros[7:9], [367.61, 504.66], atol=.005)
        self.assertEqual(ana.energias.argmax(), 8)
        np.testing.assert_allclose(ana.energias[7:9], [.093, .107], atol=.0006, rtol=0)
        self.assertEqual(alturas[8], 3)
        self.assertAlmostEqual(float(np.sum(ana.energias**2)), .20**2 / 2, places=7)

    def test_filtros_triangulares_e_conservacao_em_banda(self):
        ana = self.ana
        mascara = (ana.frequencias >= 40) & (ana.frequencias <= 12000)
        self.assertTrue(np.all(ana.filtros[:, ~mascara] == 0))
        self.assertLessEqual(np.count_nonzero(ana.filtros, axis=0).max(), 2)
        np.testing.assert_allclose(np.sum(ana.filtros[:, mascara], axis=0), 1, atol=1e-7)
        np.testing.assert_array_equal(np.flatnonzero(ana.filtros[:, 75]), [7, 8])
        ana.analisar(.20 * np.sin(2 * np.pi * 440 * self.tempo) + .10 * np.sin(2 * np.pi * 3000 * self.tempo))
        potencia = ana.potencia_espectral()
        self.assertAlmostEqual(float(np.sum(ana.energias**2)), float(potencia[mascara].sum()), places=7)

    def test_parseval_com_dc_nyquist_e_estereo(self):
        ana = AnaliseEspectral(48000, canais=2)
        amostra = np.arange(ana.nfft)
        sinais = {
            'dc': np.broadcast_to([.42, .14], (ana.nfft, 2)),
            'nyquist': (-1.0)**amostra[:, None] * [.21, -.35],
            'misto': np.column_stack((.12 + .20 * np.sin(2*np.pi*440*self.tempo),
                                      .25 * (-1.0)**amostra + .18 * np.sin(2*np.pi*3000*self.tempo))),
        }
        janela = ana.janela.astype(np.float64)
        for nome, x in sinais.items():
            with self.subTest(sinal=nome):
                ana.analisar(x)
                y = ana.buffer.astype(np.float64) * janela[:, None]
                referencia = np.mean(np.sum(y**2, axis=0)) / np.sum(janela**2)
                potencia = ana.potencia_espectral()
                np.testing.assert_allclose(potencia.sum(dtype=float), referencia, rtol=3e-7)
                if nome in ('dc', 'nyquist'):
                    k = 0 if nome == 'dc' else ana.nfft // 2
                    z = np.fft.fft(y, axis=0)[k]
                    esperado = np.mean(np.abs(z)**2) / (ana.nfft * np.sum(janela**2))
                    np.testing.assert_allclose(potencia[k], esperado, rtol=3e-7)

    def test_hann_reduz_vazamento_distante_do_pico(self):
        ana = self.ana
        x = .20 * np.sin(2 * np.pi * 443 * self.tempo)
        ana.analisar(x)
        retangular = np.abs(np.fft.rfft(x))**2
        hann = ana.potencia_espectral()
        fora = np.abs(ana.frequencias - 443) > 4 * ana.fs / ana.nfft
        self.assertLess(hann[fora].sum() / hann.sum(),
                        retangular[fora].sum() / retangular.sum() / 100)

    def test_ataque_e_decaimento(self):
        ana = self.ana
        alvo = np.full_like(ana.estado, ALTURA_MAX)
        for quadro in range(1, 13):
            altura = ana.atualizar_alturas(alvo)
            esperado = ALTURA_MAX * (1 - math.exp(-quadro * ana.dt / ana.perfil.ataque))
            np.testing.assert_allclose(ana.estado, esperado, atol=1e-6, rtol=0)
            np.testing.assert_array_equal(altura, np.full(19, np.rint(esperado)))
        inicio_queda = esperado
        for quadro in range(1, 22):
            altura = ana.atualizar_alturas(np.zeros_like(alvo))
            esperado = inicio_queda * math.exp(-quadro * ana.dt / ana.perfil.queda)
            np.testing.assert_allclose(ana.estado, esperado, atol=1e-6, rtol=0)
            np.testing.assert_array_equal(altura, np.full(19, np.rint(esperado)))

    def test_dois_tons_no_mesmo_quadro(self):
        ana = self.ana
        x = .20 * np.sin(2 * np.pi * 440 * self.tempo) + .10 * np.sin(2 * np.pi * 3000 * self.tempo)
        ana.analisar(x)
        k1, k2 = (round(f * ana.nfft / ana.fs) for f in (440, 3000))
        self.assertGreater(ana.potencia_espectral()[k1], ana.potencia_espectral()[k2])
        np.testing.assert_array_equal(np.argsort(ana.energias)[-4:], [13, 14, 7, 8])

    def test_autoteste_original_sem_teclado(self):
        autoteste()


if __name__ == '__main__':
    unittest.main()
