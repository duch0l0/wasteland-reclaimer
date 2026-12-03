# Данные бестиария для экспликации художникам (docs/art/90_Бестиарий_и_фракции.docx).
# Состав и уровни — по docs/enemies_plan.md. Каждая запись — словарь E(...).


def E(id, name, lvl, where, story, look, size, behave, strong, weak, colors, boss=False, peace=False, new=True):
    return dict(id=id, name=name, lvl=lvl, where=where, story=story, look=look, size=size, behave=behave,
                strong=strong, weak=weak, colors=colors, boss=boss, peace=peace, new=new)
