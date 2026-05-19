"""Consultas gerenciais e exportação CSV simples."""
from __future__ import annotations

import csv
import io
from datetime import date, timedelta
from app.utils.db import query


def _periodo(args):
    hoje = date.today()
    ini = args.get('data_ini') or str(hoje - timedelta(days=30))
    fim = args.get('data_fim') or str(hoje)
    return ini, fim


def resumo_gerencial(args):
    ini, fim = _periodo(args)
    params = [ini, fim]
    extra = ''
    produto = (args.get('produto') or '').strip()
    if produto:
        extra += ' AND p.nome LIKE %s'
        params.append(f'%{produto}%')
    movimentos = query(f"""
        SELECT m.tipo_movimento, p.nome, p.categoria, COALESCE(u.login,'sistema') AS usuario,
               SUM(m.quantidade) AS quantidade, SUM(m.valor_total) AS valor_total, COUNT(*) AS eventos
          FROM movimentacoes_estoque m
          JOIN produtos p ON p.id=m.id_produto
          LEFT JOIN usuarios u ON u.id=m.id_usuario
         WHERE DATE(m.criado_em) BETWEEN %s AND %s {extra}
         GROUP BY m.tipo_movimento, p.id, p.nome, p.categoria, u.login
         ORDER BY valor_total DESC, quantidade DESC
         LIMIT 500
    """, tuple(params))
    vencimentos = query("""
        SELECT p.nome, p.categoria, l.codigo_lote, l.quantidade_atual, l.data_validade,
               DATEDIFF(l.data_validade, CURDATE()) AS dias_restantes,
               (l.quantidade_atual*l.custo_unitario) AS valor_lote_custo
          FROM lotes l JOIN produtos p ON p.id=l.id_produto
         WHERE l.quantidade_atual > 0 AND l.data_validade <= DATE_ADD(CURDATE(), INTERVAL 30 DAY)
         ORDER BY l.data_validade ASC
         LIMIT 300
    """)
    estoque_baixo = query("""
        SELECT p.id, p.nome, p.categoria, p.estoque_min,
               COALESCE(SUM(l.quantidade_atual),0) AS estoque_total,
               COALESCE(SUM(l.quantidade_atual*l.custo_unitario),0) AS valor_estoque_custo
          FROM produtos p LEFT JOIN lotes l ON l.id_produto=p.id
         WHERE p.ativo=1
         GROUP BY p.id, p.nome, p.categoria, p.estoque_min
        HAVING estoque_total <= p.estoque_min
         ORDER BY p.nome
    """)
    return {'periodo': {'data_ini': ini, 'data_fim': fim}, 'movimentos': movimentos, 'vencimentos': vencimentos, 'estoque_baixo': estoque_baixo}


def to_csv(rows, campos):
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=campos, delimiter=';')
    writer.writeheader()
    for r in rows:
        writer.writerow({c: r.get(c, '') for c in campos})
    return out.getvalue().encode('utf-8-sig')
