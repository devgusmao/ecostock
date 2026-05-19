"""Regras centralizadas de permissão e mascaramento de valores."""
from __future__ import annotations

VALOR_CAMPOS = {
    'preco_referencia', 'custo_unitario', 'preco_venda_unitario',
    'valor_lote_custo', 'valor_lote_venda', 'valor_estoque_custo',
    'valor_estoque_venda', 'valor_vencido_custo', 'valor_vencido',
    'valor_risco_15d', 'valor_saida', 'valor_unitario', 'valor_total',
    'perdas_total', 'perdas', 'lucro_estimado', 'margem_percentual',
}


def pode_ver_valores(user) -> bool:
    return bool(getattr(user, 'is_admin', lambda: False)() or getattr(user, 'can_view_values', False))


def pode_gerir_relatorios(user) -> bool:
    return bool(pode_ver_valores(user) or getattr(user, 'pode_auditar', lambda: False)())


def mascarar_valores_obj(obj, user):
    """Remove campos financeiros para cargos sem permissão, inclusive em listas/dicts aninhados."""
    if pode_ver_valores(user):
        return obj
    if isinstance(obj, list):
        return [mascarar_valores_obj(item, user) for item in obj]
    if isinstance(obj, dict):
        novo = {}
        for k, v in obj.items():
            if k in VALOR_CAMPOS:
                continue
            novo[k] = mascarar_valores_obj(v, user)
        return novo
    return obj
