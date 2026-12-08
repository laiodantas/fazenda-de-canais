"""Testes de regressão das correções de base da Vila (sem tocar nos dados reais)."""
from __future__ import annotations

import json
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

import energia
import operario


class TestEnergiaSemanal(unittest.TestCase):
    def setUp(self) -> None:
        self.cfg = {"energia": {"reset_dia": "domingo", "reset_hora": "21:00"}}

    def test_referencia_do_ultimo_domingo(self) -> None:
        agora = datetime.fromisoformat("2026-12-08T12:00:00-03:00")
        ref = energia._reset_referencia(self.cfg, agora)
        self.assertEqual(ref, datetime.fromisoformat("2026-12-06T21:00:00-03:00"))

    def test_reseta_semana_vencida(self) -> None:
        data = {
            "ultimo_reset": "2026-12-01T00:00:00-03:00",
            "motores": {"opencode": {"pct_semana": 80.0}},
        }
        mudou = energia._normalize_week_counters(data, self.cfg)
        self.assertTrue(mudou)
        self.assertEqual(data["motores"]["opencode"]["pct_semana"], 0.0)
        self.assertEqual(data["ultimo_reset"], "2026-12-06T21:00:00-03:00")

    def test_nao_reseta_antes_do_domingo(self) -> None:
        data = {
            "ultimo_reset": "2026-12-07T00:00:00-03:00",
            "motores": {"opencode": {"pct_semana": 80.0}},
        }
        mudou = energia._normalize_week_counters(data, self.cfg)
        self.assertFalse(mudou)
        self.assertEqual(data["motores"]["opencode"]["pct_semana"], 80.0)

    def test_reset_diario_zera_pct_hoje(self) -> None:
        data = {
            "ultimo_reset": "2026-12-07T00:00:00-03:00",
            "motores": {
                "opencode": {"pct_semana": 30.0, "pct_hoje": 12.0, "dia_atual": "1999-01-01"},
            },
        }
        mudou = energia._normalize_counters(data, self.cfg)
        self.assertTrue(mudou)
        self.assertEqual(data["motores"]["opencode"]["pct_hoje"], 0.0)
        self.assertEqual(data["motores"]["opencode"]["pct_semana"], 30.0)


class TestPastasDeVideo(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.old_base = operario.BASE_DIR
        self.old_vila = operario.VILA_PATH
        operario.BASE_DIR = self.base
        operario.VILA_PATH = self.base / "dados" / "vila.json"
        self.casa = {
            "slug": "teste",
            "pasta": "canais/teste",
            "ultimo_video": "000",
        }
        operario.VILA_PATH.parent.mkdir(parents=True, exist_ok=True)
        operario.VILA_PATH.write_text(
            json.dumps({"casas": [self.casa]}, ensure_ascii=False), encoding="utf-8"
        )

    def tearDown(self) -> None:
        operario.BASE_DIR = self.old_base
        operario.VILA_PATH = self.old_vila
        self.tmp.cleanup()

    def test_dois_videos_nao_se_sobrescrevem(self) -> None:
        p1 = operario._proximo_video_pasta(self.casa)
        p2 = operario._proximo_video_pasta(self.casa)
        self.assertEqual(p1.name, "001")
        self.assertEqual(p2.name, "002")
        self.assertNotEqual(p1, p2)
        self.assertTrue((p1 / "01-Roteiro").is_dir())
        self.assertTrue((p2 / "02-Audio").is_dir())

    def test_pula_pasta_ja_existente(self) -> None:
        mes = self.base / "canais" / "teste" / operario.time.strftime("%Y-%m")
        (mes / "001").mkdir(parents=True)
        (mes / "002").mkdir(parents=True)
        p3 = operario._proximo_video_pasta(self.casa)
        self.assertEqual(p3.name, "003")


class TestAprovacaoIdempotente(unittest.TestCase):
    def test_segunda_aprovacao_retorna_conflito(self) -> None:
        # Evita que o import do servidor recupere tarefas reais no teste.
        with patch.object(operario.OperarioManager, "recuperar_travadas", return_value=0):
            import vila

        estado = {
            "tarefas": [
                {
                    "id": "T-TESTE-0001",
                    "estado": "aguardando_aprovacao",
                    "casa": "",
                    "papel": "auditor",
                    "proximo": "nenhum",
                    "video_pasta": None,
                    "tentativa_auditoria": 0,
                }
            ]
        }

        def fake_update(path, default, mutator):
            if str(path) == str(vila.FILA_PATH):
                data = json.loads(json.dumps(estado))
                result = mutator(data)
                estado.clear()
                estado.update(result)
                return result
            return default

        with patch.object(vila, "update_json", side_effect=fake_update), patch.object(
            vila, "append_mensagem"
        ), patch.object(vila.operario, "enfileirar_tarefa", return_value={"id": "T-NOVA"}):
            primeira = vila._aprovar_tarefa({"tarefa": "T-TESTE-0001", "decisao": "aprovar"})
            self.assertTrue(primeira["ok"])
            with self.assertRaises(vila.ConflitoVila):
                vila._aprovar_tarefa({"tarefa": "T-TESTE-0001", "decisao": "aprovar"})


if __name__ == "__main__":
    unittest.main()
