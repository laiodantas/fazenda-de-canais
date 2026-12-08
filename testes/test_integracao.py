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


class TestSandboxESeguranca(unittest.TestCase):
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
        self.assertEqual(videos_entregues, ["001", "002"])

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
