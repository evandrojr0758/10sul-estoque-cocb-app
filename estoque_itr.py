import pandas as pd
import streamlit as st
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from copy import deepcopy

SEED = [
("0027019715","PORCA AUTO TRAV SEXT BAIX M16X1,50 16MM",10),
("0027033352","PORCA AUT SEX M16X2 16MM DIN267 GV BR",10),
("0025462847","PARAFUSO ALL CIL M16X2 200MM AC LIGA OL",10),
("0027174560","BUCHA FACCHINI/0365054902",50),
("0027179005","BUCHA CJ FACCHINI/0365055001",50),
("0027019792","MANCAL LAT FEM RIVERTEC/MC501",10),
("0027019795","MANCAL RIVERTEC/MC500",10),
("0027019910","MANCAL FLANG 50,80MM AC NCP/MF006",10),
("0027251038","COLAR ALINHAM CONIC QUADR SERGOMEL/30289",10),
("0027243272","COLAR ALINHAM QUADR MANOS/019584",10),
("0027017906","PINO RIVERTEC/PI505",50),
("0027017910","ROLETE PAT RIVERTEC/PI501",50),
("0027019768","MOLA SILPA/2400110517",50),
("0027019776","MOLA SILPA/2400110037",50),
("0027019778","TRAVA ROLET SILPA/1270280028",50),
("0027017924","BUCHA RIVERTEC/BU103",50),
("0027218799","TRAVA ARANH RIVERTEC/TR091",50),
("0027017950","MANGUEIRA FLEX DEL BRAKE/DB0014",20),
("0027174139","PARAFUSO FACCHINI/0368162601",5),
("0027174074","PORCA FACCHINI/0308651901",5),
("0027130048","PARAFUSO SEXT UNF1 1/8 12POL SAE J429 RP",5),
("0027114780","PORCA 1 1/8UNF 32,53MM ASTM A307 G B",5),
("0025529981","PARAFUSO SEXT M20X2,50 100MM 12,9 RP",30),
("0025090159","PORCA SEXT M20 DIN 934 NORMAL",30),
("REC-001","Disco 4 furos",15),("REC-002","Disco 3 furos",15),
("REC-003","Gavião",15),("REC-004","Catraca de freio",30)]

def render(base, erro):
    st.title("Estoque ITR – Ferramentaria")
    st.caption("Desenvolvido por Evandro Junior")
    st.link_button("Voltar ao estoque Socorro","?pagina=painel")
    base.path = "/contents/dados/estoque_itr_ferramentaria.json"
    try:
        base.verificar_privado()
        import json, base64
        from urllib.parse import quote
        arq = base.requisitar(base.path+"?ref="+quote(base.branch,safe=""))
        if arq is None:
            dados = {"schema":1,"itens":{ni:{"descricao":d,"minimo":0,"maximo":q,"saldo":0} for ni,d,q in SEED},"movimentos":[]}
            sha = None
        else:
            dados = json.loads(base64.b64decode(arq["content"]))
            sha = arq["sha"]
    except (erro, ValueError, KeyError) as exc:
        st.error(str(exc))
        return
    itens = dados["itens"]
    atualizacoes = dados.setdefault("atualizacoes", [])
    antes = deepcopy(itens)
    def horario(valor):
        if not valor:
            return "Sem registro"
        return datetime.fromisoformat(valor).astimezone(ZoneInfo("America/Sao_Paulo")).strftime("%d/%m/%Y %H:%M:%S")
    def salvar(tipo="Atualização", responsavel="", justificativa="", inventario=False):
        agora = datetime.now(timezone.utc).isoformat()
        detalhes = []
        for ni, item in itens.items():
            anterior = antes.get(ni, {})
            if inventario or anterior != item:
                detalhes.append({"NI":ni,"Material":item["descricao"],"Saldo anterior":anterior.get("saldo"),"Saldo atualizado":item["saldo"],"Mínimo anterior":anterior.get("minimo"),"Mínimo atualizado":item["minimo"],"Máximo anterior":anterior.get("maximo"),"Máximo atualizado":item["maximo"]})
        atualizacoes.append({"data":agora,"tipo":tipo,"responsavel":responsavel,"justificativa":justificativa,"detalhes":detalhes})
        dados["ultima_atualizacao"] = agora
        try:
            base.salvar(dados,sha)
        except erro as exc:
            st.error(str(exc))
            return
        st.session_state["itr_msg"]="Movimentação ou cadastro salvo."
        st.rerun()
    def movimento(ni,tipo,q,frota,resp,obs):
        dados["movimentos"].append(dict(data=datetime.now(timezone.utc).isoformat(),NI=ni,material=itens[ni]["descricao"],tipo=tipo,quantidade=q,frota=frota,responsavel=resp,observacao=obs,saldo=itens[ni]["saldo"]))
    ultima = dados.get("ultima_atualizacao") or max((m["data"] for m in dados["movimentos"] if m.get("data")), default=None)
    st.caption("Última atualização: "+horario(ultima)+" (Brasília)")
    if msg:=st.session_state.pop("itr_msg",None):
        st.success(msg)
    tabela=pd.DataFrame([{"NI":ni,"Material":v["descricao"],"Mínimo":v["minimo"],"Máximo":v["maximo"],"Atual":v["saldo"],"Repor":max(0,v["maximo"]-v["saldo"])} for ni,v in itens.items()])
    def exportar(df,nome):
        from io import BytesIO
        b=BytesIO()
        df.to_excel(b,index=False)
        st.download_button("Exportar Excel",b.getvalue(),nome+".xlsx",key=nome)
    pagina=st.radio("Menu",["Painel","Cadastro","Movimentação","Inventário","Histórico"],horizontal=True)
    opcoes=list(itens)
    fmt=lambda ni: ni+" – "+itens[ni]["descricao"]
    if pagina=="Painel":
        a,b,c=st.columns(3)
        a.metric("Materiais",len(itens)); b.metric("Unidades",int(tabela["Atual"].sum())); c.metric("Repor",int(tabela["Repor"].sum()))
        st.caption("Saldo inicial zero até confirmação física. Mínimos iniciais zero, editáveis.")
        busca=st.text_input("Buscar NI ou material")
        if busca:
            tabela=tabela[tabela["NI"].str.contains(busca,case=False,regex=False)|tabela["Material"].str.contains(busca,case=False,regex=False)]
        if st.checkbox("Somente itens a repor"):
            tabela=tabela[tabela["Repor"]>0]
        st.dataframe(tabela,hide_index=True,use_container_width=True)
        exportar(tabela,"estoque_itr")
    elif pagina=="Cadastro":
        sel=st.selectbox("Material",[""]+opcoes,format_func=lambda n:fmt(n) if n else "Novo material")
        v=itens.get(sel,{})
        with st.form("itr_cadastro"):
            ni=st.text_input("NI",value=sel,disabled=bool(sel)).strip()
            desc=st.text_input("Descrição",value=v.get("descricao","")).strip()
            mi=st.number_input("Mínimo",min_value=0,value=v.get("minimo",0))
            ma=st.number_input("Máximo",min_value=0,value=v.get("maximo",0))
            if st.form_submit_button("Salvar"):
                if not ni or not desc or mi>ma or (not sel and ni in itens):
                    st.error("Confira NI, descrição e limites.")
                else:
                    itens[ni]={"descricao":desc,"minimo":mi,"maximo":ma,"saldo":v.get("saldo",0)}
                    salvar("Cadastro / limites")
    elif pagina=="Movimentação":
        tipo=st.radio("Tipo",["SAÍDA","ENTRADA","DEVOLUÇÃO"],horizontal=True)
        selecionados=st.multiselect("Materiais",opcoes,format_func=fmt)
        with st.form("itr_mov"):
            frota=st.text_input("FROTA (obrigatória para saída e devolução)").strip()
            resp=st.text_input("Responsável").strip()
            obs=st.text_input("Observação / origem")
            qs={ni:st.number_input(fmt(ni)+" | saldo "+str(itens[ni]["saldo"]),min_value=1,step=1,key="itr_q_"+ni) for ni in selecionados}
            if st.form_submit_button("Salvar tudo"):
                if not qs or not resp or (tipo!="ENTRADA" and not frota):
                    st.error("Preencha materiais, responsável e frota quando exigida.")
                elif tipo=="SAÍDA" and any(q>itens[n]["saldo"] for n,q in qs.items()):
                    st.error("Saldo insuficiente. Nenhuma baixa realizada.")
                else:
                    for n,q in qs.items():
                        itens[n]["saldo"]+=-q if tipo=="SAÍDA" else q
                        movimento(n,tipo,q,frota,resp,obs)
                    salvar(tipo,resp,obs)
    elif pagina=="Inventário":
        st.subheader("Inventário geral – Ferramentaria")
        st.caption("Informe a quantidade física de cada material na tabela. Os saldos atuais vêm preenchidos como referência. Todas as conferências serão registradas no histórico, inclusive sem diferenças.")
        inv = tabela[["NI","Material","Mínimo","Máximo","Atual"]].copy()
        inv["Quantidade física"] = inv["Atual"].astype(int)
        with st.form("itr_inv_lote"):
            editado = st.data_editor(
                inv, hide_index=True, use_container_width=True,
                height=min(1100, 38*(len(inv)+1)),
                num_rows="fixed",
                disabled=["NI","Material","Mínimo","Máximo","Atual"],
                column_config={"Quantidade física":st.column_config.NumberColumn("Quantidade física",min_value=0,step=1,format="%d",required=True)},
                key="itr_inv_"+str(sha or "inicial"))
            resp=st.text_input("Responsável").strip()
            obs=st.text_input("Justificativa",value="Inventário físico").strip()
            if st.form_submit_button("Salvar inventário",type="primary",use_container_width=True):
                linhas=editado.to_dict("records")
                if not resp or not obs:
                    st.error("Informe responsável e justificativa.")
                elif len(linhas)!=len(itens) or set(x["NI"] for x in linhas)!=set(itens) or any(pd.isna(x["Quantidade física"]) or x["Quantidade física"]<0 or int(x["Quantidade física"])!=x["Quantidade física"] for x in linhas):
                    st.error("Confira todas as quantidades. Utilize números inteiros não negativos.")
                else:
                    alterados=0
                    for x in linhas:
                        ni=x["NI"]
                        q=int(x["Quantidade física"])
                        delta=q-itens[ni]["saldo"]
                        if delta:
                            itens[ni]["saldo"]=q
                            movimento(ni,"INVENTÁRIO",delta,"",resp,obs)
                            alterados+=1
                    salvar("Inventário",resp,obs,inventario=True)
    else:
        st.subheader("Histórico de atualizações")
        if atualizacoes:
            resumo=pd.DataFrame([{"Data/hora":horario(a["data"]),"Tipo":a["tipo"],"Responsável":a["responsavel"],"Justificativa":a["justificativa"],"Itens registrados":len(a["detalhes"])} for a in reversed(atualizacoes)])
            st.dataframe(resumo,hide_index=True,use_container_width=True)
            exportar(resumo,"atualizacoes_itr")
            idx=st.selectbox("Consultar detalhes da atualização",list(range(len(atualizacoes)-1,-1,-1)),format_func=lambda i: horario(atualizacoes[i]["data"])+" – "+atualizacoes[i]["tipo"])
            detalhes=pd.DataFrame(atualizacoes[idx]["detalhes"])
            st.dataframe(detalhes,hide_index=True,use_container_width=True)
            exportar(detalhes,"detalhes_atualizacao_itr")
        else:
            st.info("Nenhuma atualização registrada no novo histórico.")
        st.subheader("Histórico de movimentações")
        hist=pd.DataFrame(dados["movimentos"])
        if hist.empty:
            st.info("Nenhuma movimentação.")
        else:
            f=st.text_input("Filtrar frota")
            if f: hist=hist[hist["frota"].str.contains(f,case=False,regex=False)]
            st.dataframe(hist.iloc[::-1],hide_index=True,use_container_width=True)
            exportar(hist,"historico_itr")
