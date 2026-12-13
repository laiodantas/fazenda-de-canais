"""Testes de integração ponta a ponta: sandbox P0-7, pipeline completo, API CSRF/202, Cérebro, Consultório e Demolidor."""
from __future__ import annotations

import json
import os
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

import energia
import operario
import storage
import vila
import pesquisador
import pipeline_hibrido
import asyncio
import subprocess
import shutil
import sys


def _patch_dirs(tmp_base: Path):
    """Redireciona todas as pastas de dados/canais/memória para um diretório temporário isolado."""
    dados = tmp_base / "dados"
    canais = tmp_base / "canais"
    memoria = tmp_base / "memoria"
    correio = tmp_base / "correio"
    relatorios = tmp_base / "relatorios"
    cerebro = dados / "cerebro"
    tarefas = dados / "tarefas"
    for d in (dados, canais, memoria, correio, relatorios, cerebro, tarefas):
        d.mkdir(parents=True, exist_ok=True)

    cfg_path = tmp_base / "config.json"
    cfg_real = json.loads((storage.BASE_DIR / "config.json").read_text(encoding="utf-8"))
    cfg_real["motores"]["modo_execucao"] = "simulacao"
    cfg_path.write_text(json.dumps(cfg_real, ensure_ascii=False), encoding="utf-8")

    (dados / "vila.json").write_text('{"casas":[]}', encoding="utf-8")
    (dados / "fila.json").write_text('{"tarefas":[]}', encoding="utf-8")
    (dados / "mensagens.json").write_text('{"mensagens":[]}', encoding="utf-8")
    (dados / "consultorio.json").write_text('{"agendamentos":[]}', encoding="utf-8")
    (dados / "energia.json").write_text('{"ultimo_reset":"","motores":{},"livro_caixa":[]}', encoding="utf-8")

    return [
        patch.object(storage, "BASE_DIR", tmp_base),
        patch.object(storage, "DADOS_DIR", dados),
        patch.object(storage, "CANAIS_DIR", canais),
        patch.object(storage, "MEMORIA_DIR", memoria),
        patch.object(storage, "CORREIO_DIR", correio),
        patch.object(storage, "RELATORIOS_DIR", relatorios),
        patch.object(energia, "CONFIG_PATH", cfg_path),
        patch.object(energia, "ENERGIA_PATH", dados / "energia.json"),
        patch.object(operario, "BASE_DIR", tmp_base),
        patch.object(operario, "DADOS_DIR", dados),
        patch.object(operario, "CANAIS_DIR", canais),
        patch.object(operario, "MEMORIA_DIR", memoria),
        patch.object(operario, "CORREIO_DIR", correio),
        patch.object(operario, "RELATORIOS_DIR", relatorios),
        patch.object(operario, "CONFIG_PATH", cfg_path),
        patch.object(operario, "VILA_PATH", dados / "vila.json"),
        patch.object(operario, "FILA_PATH", dados / "fila.json"),
        patch.object(operario, "CONSULTORIO_PATH", dados / "consultorio.json"),
        patch.object(operario, "TAREFAS_DIR", tarefas),
        patch.object(operario, "_QUEUE_LOCK_PATH", dados / "operario.lock"),
        patch.object(vila, "BASE_DIR", tmp_base),
        patch.object(vila, "DADOS_DIR", dados),
        patch.object(vila, "CANAIS_DIR", canais),
        patch.object(vila, "MEMORIA_DIR", memoria),
        patch.object(vila, "CORREIO_DIR", correio),
        patch.object(vila, "RELATORIOS_DIR", relatorios),
        patch.object(vila, "CONFIG_PATH", cfg_path),
        patch.object(vila, "VILA_PATH", dados / "vila.json"),
        patch.object(vila, "FILA_PATH", dados / "fila.json"),
        patch.object(vila, "MENSAGENS_PATH", dados / "mensagens.json"),
        patch.object(vila, "CONSULTORIO_PATH", dados / "consultorio.json"),
        patch.object(vila, "CEREBRO_DIR", cerebro),
    ]


class AmbienteIsolado(unittest.TestCase):
    def aplicar(self, mock):
        resultado = mock.start()
        self.addCleanup(mock.stop)
        return resultado

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.patches = _patch_dirs(self.base)
        for p in self.patches:
            p.start()

    def tearDown(self) -> None:
        for p in reversed(self.patches):
            p.stop()
        self.tmp.cleanup()

class TestSandboxESeguranca(AmbienteIsolado):
    def test_policy_nunca_expoe_raiz_nem_env(self) -> None:
        casa = {"slug": "canal-a", "pasta": "canais/canal-a"}
        pol_rot = operario._policy_for_role("roteirista", casa)
        self.assertEqual(pol_rot["codex_sandbox"], "workspace-write")
        self.assertNotIn(self.base.resolve(), [d.resolve() for d in pol_rot["add_dirs"]])
        op_cfg = json.loads(pol_rot["opencode_config_json"])
        self.assertEqual(op_cfg["permission"]["external_directory"], "deny")
        self.assertEqual(op_cfg["permission"]["read"]["**/.env"], "deny")
        self.assertEqual(op_cfg["permission"]["edit"]["vila.py"], "deny")

        pol_bib = operario._policy_for_role("bibliotecario", None)
        op_bib = json.loads(pol_bib["opencode_config_json"])
        self.assertEqual(op_bib["permission"]["bash"], "deny")
        self.assertIn("Bash", pol_bib["claude_disallowed_tools"])

        pol_cer = operario._policy_for_role("estrategista", casa)
        self.assertEqual(pol_cer["codex_sandbox"], "read-only")
        self.assertEqual(pol_cer["add_dirs"], [])
        self.assertEqual(json.loads(pol_cer["opencode_config_json"])["permission"]["edit"], "deny")

    def test_ambiente_agente_remove_segredos(self) -> None:
        with patch.dict(os.environ, {"YOUTUBE_API_KEY": "yt-secret", "PEXELS_API_KEY": "px-secret"}, clear=False):
            env_paut = storage.ambiente_seguro_agente("pauteiro")
            self.assertNotIn("YOUTUBE_API_KEY", env_paut)
            self.assertNotIn("PEXELS_API_KEY", env_paut)

            with patch.object(storage, "get_secret", side_effect=lambda k, d="": "px-secret" if k == "PEXELS_API_KEY" else d):
                env_ed = storage.ambiente_seguro_agente("editor")
                self.assertEqual(env_ed.get("PEXELS_API_KEY"), "px-secret")
                self.assertNotIn("YOUTUBE_API_KEY", env_ed)

    def test_parse_relatorio_pega_ultimo_bloco(self) -> None:
        texto = (
            "Lembrando o modelo:\n"
            "=== RELATORIO VILA ===\nstatus: parcial\nresumo: modelo citado\n=== FIM ===\n\n"
            "Agora o resultado real:\n"
            "=== RELATORIO VILA ===\nstatus: feito\nnota: 9.4\nresumo: Video finalizado.\nproximo: carteiro\n=== FIM ===\n"
        )
        parsed = operario.parse_relatorio(texto)
        self.assertTrue(parsed["encontrado"])
        self.assertEqual(parsed["status"], "feito")
        self.assertEqual(parsed["nota"], 9.4)
        self.assertEqual(parsed["proximo"], "carteiro")
        self.assertEqual(parsed["resumo"], "Video finalizado.")


class TestPipelineCompletoSimulacao(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.patches = _patch_dirs(self.base)
        for p in self.patches:
            p.start()

    def tearDown(self) -> None:
        for p in reversed(self.patches):
            p.stop()
        self.tmp.cleanup()

    def test_fluxo_dois_videos_e_devolucao_auditor_e_parcial(self) -> None:
        casa = vila._criar_casa({"nome": "Canal Integracao", "nicho": "Historia", "iniciar_pauta": True})
        slug = casa["slug"]

        # 1. Pauteiro roda -> gera 5 temas e aguarda aprovação (pasta 001)
        mgr = operario.OperarioManager(auto_recover=False)
        res = mgr.rodar_ciclo()
        self.assertEqual(len(res), 1)
        self.assertEqual(res[0]["estado"], "aguardando_aprovacao")

        # Enfileirar organizador/shorteiro não deve criar novas pastas vazias (002/003)
        t_org = operario.enfileirar_tarefa(slug, "organizador", "Otimizar playlists.")
        self.assertTrue(str(t_org["video_pasta"]).endswith("001"))

        # 2. Aprovar 2 temas no Pauteiro -> cria 2 Roteiristas (001 e 002)
        vila_data = storage.read_json(vila.VILA_PATH, {"casas": []})
        temas = vila_data["casas"][0]["temas_pendentes"]
        ap = vila._aprovar_temas_pauteiro({"casa": slug, "selecionados": [temas[0]["id"], temas[1]["id"]]})
        self.assertEqual(len(ap["criadas"]), 2)

        fila = storage.read_json(vila.FILA_PATH, {"tarefas": []})["tarefas"]
        rot_tasks = [t for t in fila if t["papel"] == "roteirista"]
        self.assertEqual(len(rot_tasks), 2)
        self.assertEqual(sorted(Path(t["video_pasta"]).name for t in rot_tasks), ["001", "002"])

        # 3. Rodar pipeline completo até entregar ambos no Correio
        for _ in range(20):
            mgr.rodar_ciclo()
            fila_now = storage.read_json(vila.FILA_PATH, {"tarefas": []})["tarefas"]
            pends = [t for t in fila_now if t["estado"] == "aguardando_aprovacao"]
            for p in pends:
                vila._aprovar_tarefa({"tarefa": p["id"], "decisao": "aprovar"})
            em_aberto = [t for t in storage.read_json(vila.FILA_PATH, {"tarefas": []})["tarefas"] if t["estado"] in ("fila", "fazendo", "aguardando_aprovacao")]
            if not em_aberto:
                break

        pacotes = vila._listar_correio()
        videos_entregues = sorted(p["video"] for p in pacotes if p["casa"] == slug)
        mes = time.strftime("%Y-%m")
        self.assertEqual(videos_entregues, [f"sim-{mes}-001", f"sim-{mes}-002"])
        self.assertTrue(all(p["simulado"] and not p["pronto"] for p in pacotes))

        # 4. Testar auto-devolução do Auditor (nota baixa -> devolve para Editor com tentativa_auditoria=1)
        t_aud = operario.enfileirar_tarefa(slug, "auditor", "[FORCAR_NOTA_BAIXA] Checar corte.", video_pasta=f"canais/{slug}/{time.strftime('%Y-%m')}/001")
        out_aud = operario.processar_tarefa(t_aud)
        self.assertEqual(out_aud["auto_devolvido_para"], "editor")
        fila_pos = storage.read_json(vila.FILA_PATH, {"tarefas": []})["tarefas"]
        ed_dev = [t for t in fila_pos if t.get("pai") == t_aud["id"]]
        self.assertEqual(len(ed_dev), 1)
        self.assertEqual(ed_dev[0]["papel"], "editor")
        self.assertEqual(ed_dev[0]["tentativa_auditoria"], 1)

        # 5. Testar que tarefa com status 'parcial' NÃO dispara próximo passo
        t_parc = operario.enfileirar_tarefa(slug, "roteirista", "Teste parcial")
        fake_parcial = "=== RELATORIO VILA ===\nstatus: parcial\nresumo: Faltou cena 3.\nproximo: narrador\n=== FIM ==="
        with patch.object(operario, "executar_simulacao", return_value=(0, fake_parcial, 0.0)):
            r_parc = operario.processar_tarefa(t_parc)
        self.assertEqual(r_parc["estado"], "parcial")
        fila_final = storage.read_json(vila.FILA_PATH, {"tarefas": []})["tarefas"]
        filhos_parc = [t for t in fila_final if t.get("pai") == t_parc["id"]]
        self.assertEqual(filhos_parc, [])


class TestEsteira(AmbienteIsolado):
    def setUp(self):
        super().setUp()
        self.slug = vila._criar_casa({"nome": "Teste", "iniciar_pauta": False})["slug"]
        self.manager = operario.OperarioManager()
        self.aplicar(patch.object(operario.time, "sleep", return_value=None))

    def test_selecao_invalida_nao_aprova_nem_perde_temas(self):
        t = operario.enfileirar_tarefa(self.slug, "pauteiro", "Pesquisar")
        operario.processar_tarefa(t)
        for ids in ([], ["antigo"]):
            with self.assertRaises((ValueError, vila.ConflitoVila)):
                vila._aprovar_temas_pauteiro({"casa": self.slug, "selecionados": ids})
        self.assertEqual(len(operario._buscar_casa(self.slug)["temas_pendentes"]), 5)
        with self.assertRaises(vila.ConflitoVila):
            vila._aprovar_tarefa({"tarefa": t["id"]})

    def test_cancelar_durante_simulacao_nao_cria_filhos(self):
        t = operario.enfileirar_tarefa(self.slug, "narrador", "Narrar")
        def cancelar(tarefa, casa):
            operario.cancelar_tarefa(tarefa["id"])
            return 0, "=== RELATORIO VILA ===\nstatus: feito\nproximo: editor\n=== FIM ===", 0
        with patch.object(operario, "executar_simulacao", side_effect=cancelar):
            self.manager.rodar_ciclo()
        self.assertEqual([x["estado"] for x in storage.read_json(operario.FILA_PATH)["tarefas"]], ["cancelada"])

    def test_trava_nao_permite_dois_ciclos_no_mesmo_processo(self):
        self.assertTrue(operario._acquire_queue_lock())
        try:
            self.assertFalse(operario._acquire_queue_lock())
        finally:
            operario._release_queue_lock()

    def test_pauta_em_lote_espera_a_selecao_anterior(self):
        for i in range(2):
            operario.enfileirar_tarefa(self.slug, "pauteiro", f"Pesquisar {i}")
        self.manager.rodar_ciclo()
        self.assertEqual(self.manager.rodar_ciclo(), [])
        tema = operario._buscar_casa(self.slug)["temas_pendentes"][0]
        vila._aprovar_temas_pauteiro({"casa": self.slug, "selecionados": [tema["id"]]})
        self.assertEqual(len(self.manager.rodar_ciclo()), 2)

    def test_pauta_real_chega_ao_painel_e_ao_roteiro(self):
        cfg = storage.read_json(operario.CONFIG_PATH)
        cfg["motores"]["modo_execucao"] = "real"
        storage.write_json(operario.CONFIG_PATH, cfg)
        t = operario.enfileirar_tarefa(self.slug, "pauteiro", "Pesquisar")
        out = '=== RELATORIO VILA ===\nstatus: feito\ntemas: [{"titulo":"Lua","gancho":"Marés"}]\nproximo: roteirista\n=== FIM ==='
        with patch.object(operario, "executar_opencode", return_value=(0, out, 0)):
            self.assertEqual(operario.processar_tarefa(t)["estado"], "aguardando_aprovacao")
        tema = operario._buscar_casa(self.slug)["temas_pendentes"][0]
        vila._aprovar_temas_pauteiro({"casa": self.slug, "selecionados": [tema["id"]]})
        rot = storage.read_json(operario.FILA_PATH)["tarefas"][-1]
        self.assertIn("Lua", rot["instrucao"])
        self.assertEqual(rot["video_pasta"], t["video_pasta"])

    def test_erro_cli_prevalece_sobre_relatorio(self):
        t = operario.enfileirar_tarefa(self.slug, "auditor", "Conferir")
        out = "=== RELATORIO VILA ===\nstatus: feito\nnota: 5\nproximo: carteiro\n=== FIM ==="
        with patch.object(operario, "executar_simulacao", return_value=(1, out, 0)):
            self.assertEqual(operario.processar_tarefa(t)["estado"], "falhou")
        self.assertEqual(len(storage.read_json(operario.FILA_PATH)["tarefas"]), 1)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "Requer FFmpeg e FFprobe")
    def test_carteiro_real_exige_artefatos_e_video_com_audio(self):
        from PIL import Image
        cfg = storage.read_json(operario.CONFIG_PATH)
        cfg["motores"]["modo_execucao"] = "real"
        storage.write_json(operario.CONFIG_PATH, cfg)
        aud = operario.enfileirar_tarefa(self.slug, "auditor", "Conferir")
        vp = self.base / aud["video_pasta"]
        postar = vp / "03-Postar"
        (postar / "PACOTE.md").write_text("# Teste de entrega")
        (postar / "creditos.csv").write_text("fonte,licenca\nlocal,propria")
        (vp / "02-Audio/narracao.srt").write_text("1\n00:00:00,000 --> 00:00:00,900\nTeste\n")
        Image.new("RGB", (160, 90), "blue").save(postar / "capa_A.png")
        out = "=== RELATORIO VILA ===\nstatus: feito\nnota: 9.5\nproximo: carteiro\n=== FIM ==="
        with patch.object(operario, "executar_opencode", return_value=(0, out, 0)):
            self.assertEqual(operario.processar_tarefa(aud)["estado"], "aguardando_aprovacao")
            vila._aprovar_tarefa({"tarefa": aud["id"]})
            tarefa = storage.read_json(operario.FILA_PATH)["tarefas"][-1]
            self.assertEqual(tarefa["papel"], "carteiro")
            self.assertEqual(operario.processar_tarefa(tarefa)["estado"], "falhou")
            cmd = ["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "color=blue:s=160x90:d=1"]
            final = str(postar / "final.mp4")
            subprocess.run(cmd + [final], check=True)
            self.assertEqual(operario.processar_tarefa(tarefa)["estado"], "falhou")
            self.assertEqual(vila._listar_correio(), [])
            # Exercita o renderizador do kit com mídia sintética e sem depender de serviços.
            kit = Path(__file__).resolve().parents[1] / "skills/Video-Cinematografico"
            projeto = vp / "04-Material/projeto teste"
            projeto.mkdir()
            Path(final).rename(projeto / "cena.mp4")
            subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "sine=frequency=440:duration=1",
                            str(projeto / "voz.mp3")], check=True)
            storage.write_json(projeto / "projeto.json", {"slug": "teste", "etapas": {}})
            storage.write_json(projeto / "04-montagem/decupagem.json", {
                "formato": {"largura": 160, "altura": 90, "fps": 25},
                "tomadas": [{"id": 1, "inicio": 0, "fim": 1, "fonte": "cena.mp4", "movimento": "nenhum"}],
                "audio": {"narracao": "voz.mp3"},
            })
            subprocess.run([sys.executable, "ferramentas/montar.py", "--projeto", str(projeto), "--saida", final],
                           cwd=kit, check=True, timeout=60, stdout=subprocess.DEVNULL)
            subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-i", final, "-f", "null", "-"], check=True)
            self.assertEqual(operario.processar_tarefa(tarefa)["estado"], "feito")
        pkg, = vila._listar_correio()
        self.assertTrue(pkg["pronto"])
        self.assertIn("final.mp4", pkg["arquivos"])
        self.assertEqual(pkg["video"], f"{vp.parent.name}-{vp.name}")
        vila._invalidate_state_cache()
        self.assertEqual(vila.montar_estado()["casas"][0]["esteira"]["prontos"], 1)
        (self.base / pkg["caminho"] / "final.mp4").write_bytes(b"")
        self.assertFalse(vila._listar_correio()[0]["pronto"])
        vila._invalidate_state_cache()

    def test_auditor_espera_capa_do_mesmo_video(self):
        rot = operario.enfileirar_tarefa(self.slug, "roteirista", "Tema")
        self.manager.rodar_ciclo()
        ids = vila._aprovar_tarefa({"tarefa": rot["id"]})
        self.manager.rodar_ciclo()
        self.manager.rodar_ciclo()
        self.assertEqual(self.manager.rodar_ciclo(), [])
        vila._aprovar_tarefa({"tarefa": ids["paralela"]})
        for _ in range(3):
            self.manager.rodar_ciclo()
        auds = [t for t in storage.read_json(operario.FILA_PATH)["tarefas"] if t["papel"] == "auditor"]
        self.assertEqual([t["estado"] for t in auds], ["aguardando_aprovacao"])

    def test_coleta_vazia_preserva_levantamento(self):
        self.aplicar(patch.multiple(pesquisador, BASE_DIR=self.base, DADOS_DIR=self.base / "dados", CANAIS_DIR=self.base / "canais"))
        self.aplicar(patch.object(pipeline_hibrido, "resolve_cli_prefix", return_value=["yt-dlp"]))
        proc = self.aplicar(patch.object(subprocess, "run"))
        proc.return_value = subprocess.CompletedProcess([], 0, '{"title":"x","view_count":30}\n{"title":"y","view_count":null}', "")
        url = "https://www.youtube.com/@NASA?si=abc"
        res = pesquisador.coletar_outliers_canais([url], self.slug)
        self.assertEqual(proc.call_args.args[0][-1], "https://www.youtube.com/@NASA/videos")
        self.assertEqual(res["total_videos"], 1)
        proc.return_value = subprocess.CompletedProcess([], 1, "", "offline")
        self.assertFalse(pesquisador.coletar_outliers_canais([url], self.slug)["ok"])
        self.assertEqual(storage.read_json(self.base / "dados/analise/teste/outliers_referencias.json")["total_videos"], 1)

    def test_legenda_usa_marcas_reais_e_preserva_audio_ao_falhar(self):
        mp3, srt = self.base / "voz.mp3", self.base / "voz.srt"
        async def chunks():
            yield {"type": "audio", "data": b"voz"}
            yield {"type": "SentenceBoundary", "offset": 10000000, "duration": 62000000, "text": "Fim."}
        async def falha():
            yield {"type": "audio", "data": b"cortado"}
            raise RuntimeError("Rede")
        with patch("edge_tts.Communicate") as comm:
            comm.return_value.stream.side_effect = [chunks(), falha()]
            asyncio.run(pipeline_hibrido._edge_tts_gerar("Fim.", "voz", mp3, srt))
            self.assertIn("00:00:07,200", srt.read_text())
            with self.assertRaises(RuntimeError):
                asyncio.run(pipeline_hibrido._edge_tts_gerar("Fim.", "voz", mp3, srt))
            self.assertEqual(mp3.read_bytes(), b"voz")


class TestHttpApiSegurancaEJobs(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.patches = _patch_dirs(self.base)
        for p in self.patches:
            p.start()
        vila._invalidate_state_cache()
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), vila.VilaHandler)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.url = f"http://127.0.0.1:{self.port}"

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        for p in reversed(self.patches):
            p.stop()
        self.tmp.cleanup()

    def _req(self, method: str, path: str, body: bytes | dict | None = None, headers: dict[str, str] | None = None) -> tuple[int, bytes]:
        hdrs = dict(headers or {})
        data = None
        if isinstance(body, dict):
            data = json.dumps(body).encode("utf-8")
            hdrs.setdefault("Content-Type", "application/json")
        elif isinstance(body, bytes):
            data = body
        req = urllib.request.Request(f"{self.url}{path}", data=data, headers=hdrs, method=method)
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                return resp.status, resp.read()
        except urllib.error.HTTPError as err:
            try:
                return err.code, err.read()
            finally:
                err.close()

    def test_limpeza_exige_pacote_postado_e_mes_exato(self):
        auth = {"X-Vila-CSRF": vila.CSRF_TOKEN, "Origin": self.url}
        for mes in ("2026-11", "2026-12"):
            pasta = self.base / "canais/teste" / mes / "001/04-Material"
            pasta.mkdir(parents=True)
            (pasta / "clip.mp4").touch()
        url = "/api/correio/limpar"
        body = {"casa": "teste", "video": "2026-12-001", "simular": True}
        self.assertEqual(self._req("POST", url, body, auth)[0], 400)
        pkg = self.base / "correio/teste/2026-12-001"
        pkg.mkdir(parents=True)
        (pkg / ".postado").touch()
        status, raw = self._req("POST", url, body, auth)
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(raw)["arquivos"], ["canais/teste/2026-12/001/04-Material/clip.mp4"])
        for invalido in ("", "001"):
            self.assertEqual(self._req("POST", url, {**body, "video": invalido}, auth)[0], 400)

    def test_correcao_direta_preserva_video_em_lote(self):
        slug = vila._criar_casa({"nome": "Canal", "iniciar_pauta": False})["slug"]
        aud = operario.enfileirar_tarefa(slug, "auditor", "Conferir primeiro")
        operario.processar_tarefa(aud)
        operario.enfileirar_tarefa(slug, "roteirista", "Segundo")
        body = {"casa": slug, "tarefa": aud["id"], "papel_destino": "editor", "texto": "Revisar"}
        auth = {"X-Vila-CSRF": vila.CSRF_TOKEN, "Origin": self.url}
        status, raw = self._req("POST", "/api/auditor/correcao", body, auth)
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(raw)["tarefa"]["video_pasta"], aud["video_pasta"])
        with self.assertRaises(vila.ConflitoVila):
            vila._aprovar_tarefa({"tarefa": aud["id"]})

    def test_csrf_origem_validacao_jobs_consultorio_range_e_demolidor(self) -> None:
        # 1. HTML injeta meta CSRF
        st, html = self._req("GET", "/")
        self.assertEqual(st, 200)
        self.assertIn(f'name="vila-csrf" content="{vila.CSRF_TOKEN}"'.encode("utf-8"), html)

        # 2. POST sem CSRF -> 403; Origin: null -> 403; Origin externo -> 403
        st_no_csrf, _ = self._req("POST", "/api/analista/rodar", {})
        self.assertEqual(st_no_csrf, 403)

        st_null, _ = self._req("POST", "/api/analista/rodar", {}, {"X-Vila-CSRF": vila.CSRF_TOKEN, "Origin": "null"})
        self.assertEqual(st_null, 403)

        st_ext, _ = self._req("POST", "/api/analista/rodar", {}, {"X-Vila-CSRF": vila.CSRF_TOKEN, "Origin": "https://evil.example"})
        self.assertEqual(st_ext, 403)

        auth = {"X-Vila-CSRF": vila.CSRF_TOKEN, "Origin": self.url}

        # 3. JSON null ou lista -> 400 (nunca 500)
        st_null_json, _ = self._req("POST", "/api/tarefa", b"null", {**auth, "Content-Type": "application/json"})
        self.assertEqual(st_null_json, 400)

        # 4. Papel inválido -> 400
        st_bad_role, _ = self._req("POST", "/api/tarefa", {"casa": "", "papel": "inexistente"}, auth)
        self.assertEqual(st_bad_role, 400)

        # 5. Criar casa e testar Consultório limite 10
        st_c, raw_c = self._req("POST", "/api/casa", {"acao": "criar", "nome": "Casa API", "iniciar_pauta": False}, auth)
        self.assertEqual(st_c, 200)
        slug = json.loads(raw_c)["casa"]["slug"]

        st_q1, _ = self._req("POST", "/api/consultorio", {"acao": "adicionar", "casa": slug, "papel": "pauteiro", "quantidade": 8}, auth)
        self.assertEqual(st_q1, 200)
        st_q2, _ = self._req("POST", "/api/consultorio", {"acao": "adicionar", "casa": slug, "papel": "pauteiro", "quantidade": 3}, auth)
        self.assertEqual(st_q2, 400)

        # 6. Cérebro assíncrono (202 + /api/job) com continuidade de histórico
        st_b1, raw_b1 = self._req("POST", "/api/cerebro/mensagem", {"casa": slug, "mensagem": "Primeira pergunta"}, auth)
        self.assertEqual(st_b1, 202)
        jid1 = json.loads(raw_b1)["job_id"]
        job1 = None
        for _ in range(30):
            _, jraw = self._req("GET", f"/api/job?id={jid1}")
            job1 = json.loads(jraw)
            if job1["estado"] != "rodando":
                break
            time.sleep(0.05)
        self.assertEqual(job1["estado"], "concluido")
        cid = job1["resultado"]["conversa"]["id"]

        st_b2, raw_b2 = self._req("POST", "/api/cerebro/mensagem", {"casa": slug, "conversa_id": cid, "mensagem": "Segunda pergunta", "sync": True}, auth)
        self.assertEqual(st_b2, 200)
        conv2 = json.loads(raw_b2)["conversa"]
        self.assertEqual(len(conv2["mensagens"]), 4)
        self.assertIn("continuando conversa", conv2["mensagens"][-1]["texto"])

        # 7. Streaming Range válido (206), inválido (416) e HEAD (200)
        sample = self.base / "canais" / slug / "amostra.bin"
        sample.write_bytes(b"0123456789ABCDEF")
        rel = f"canais/{slug}/amostra.bin"
        st_head, head_body = self._req("HEAD", f"/arquivo?c={rel}")
        self.assertEqual(st_head, 200)
        self.assertEqual(head_body, b"")

        st_rng, rng_body = self._req("GET", f"/arquivo?c={rel}", headers={"Range": "bytes=2-5"})
        self.assertEqual(st_rng, 206)
        self.assertEqual(rng_body, b"2345")

        st_bad_rng, _ = self._req("GET", f"/arquivo?c={rel}", headers={"Range": "bytes=999-1200"})
        self.assertEqual(st_bad_rng, 416)

        # 8. Demolidor limpa correio, analise, cerebro e cancela tarefas pendentes
        (self.base / "correio" / slug / "001").mkdir(parents=True, exist_ok=True)
        (self.base / "dados" / "analise" / slug).mkdir(parents=True, exist_ok=True)
        operario.enfileirar_tarefa(slug, "pauteiro", "Pendente que deve ser cancelada")

        enviados: list[str] = []
        with patch.object(vila.lixeira, "enviar_para_lixeira", side_effect=lambda p: enviados.append(Path(p).name) or {"ok": True}):
            st_del, raw_del = self._req("POST", "/api/casa", {"acao": "apagar", "slug": slug, "confirmacao": "Casa API"}, auth)
        self.assertEqual(st_del, 200)
        res_del = json.loads(raw_del)
        self.assertEqual(len(res_del["tarefas_canceladas"]), 1)
        self.assertIn(f"{slug}.json", enviados)
        self.assertGreaterEqual(len(enviados), 5)


if __name__ == "__main__":
    unittest.main()
