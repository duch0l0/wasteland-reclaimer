# Акт I: очередь персонажей на 3D

Сгенерировано из данных игры (карты, data/folks.json, src/game/crime.py) 04.12.2026. Конвейер и ТЗ на
исходник — `docs/art/3d_sources.md`. Каждому: 3 вида в позе «А», пустые руки; оружие — отдельной моделью
(id = "icon" предмета в data/items.json), берётся из `art_source/3d/_lib/weapons/` или заказывается в Tripo.

Порядок: 1) донор Мо (покупаем движения один раз), 2) бойцы городов (стража, громилы — у них бой важнее всего),
3) остальные именные, 4) жители из folks, 5) враги-люди.

## Пятнадцатая — именные (20)

| ключ | имя | роль в бою | оружие | исходник |
|---|---|---|---|---|
| blondie | Блонди | elite | smg | есть (3/4, перевести в «А») |
| dale | Дейл | guard | pistol10 | есть (3/4, перевести в «А») |
| dex | Наёмник Дэкс | elite | smg | есть (3/4, перевести в «А») |
| mo | Мо «Ведро» | brawler | sawedoff | есть (3/4, перевести в «А») |
| sheriff | Шериф Брэддок | guard | pistol10 | есть (3/4, перевести в «А») |
| ada | Смотрительница Ада | civilian | — (кулаки) | есть (3/4, перевести в «А») |
| doc | Док Мира | civilian | — (кулаки) | есть (3/4, перевести в «А») |
| dog | Рыжий пёс | civilian | — (кулаки) | нарисовать |
| gena | Ржавый Гена | civilian | — (кулаки) | есть (3/4, перевести в «А») |
| ghoul_kid_a | Томми | civilian | — (кулаки) | есть (3/4, перевести в «А») |
| ghoul_kid_b | Сью | civilian | — (кулаки) | есть (3/4, перевести в «А») |
| ghoul_kid_c | Маленький Джо | civilian | — (кулаки) | есть (3/4, перевести в «А») |
| lenny | Лен | civilian | — (кулаки) | есть (3/4, перевести в «А») |
| loner | Панк-одиночка | civilian | — (кулаки) | есть (3/4, перевести в «А») |
| marta | Марта | civilian | — (кулаки) | есть (3/4, перевести в «А») |
| miss_lane | Мисс Лейн | civilian | — (кулаки) | есть (3/4, перевести в «А») |
| silas | Брат Сайлас | civilian | — (кулаки) | есть (3/4, перевести в «А») |
| tess | Тесс | civilian | — (кулаки) | есть (3/4, перевести в «А») |
| turtle | Черепан | civilian | — (кулаки) | есть (3/4, перевести в «А») |
| walt | Старик Уолт | civilian | — (кулаки) | есть (3/4, перевести в «А») |

## Бейкер — именные (21)

| ключ | имя | роль в бою | оружие | исходник |
|---|---|---|---|---|
| acolyte_a | Послушница | cultist | — (посох — заказать модель) | нарисовать |
| acolyte_b | Послушник | cultist | — (посох — заказать модель) | нарисовать |
| anselm | Брат Ансельм | cultist | — (посох — заказать модель) | нарисовать |
| hollis | Холлис | elite | smg | нарисовать |
| iskra | Искра | cultist | — (посох — заказать модель) | нарисовать |
| marla | Марла | cultist | — (посох — заказать модель) | нарисовать |
| nick | Ник Грек | brawler | sawedoff | нарисовать |
| tobias | Брат Тобиас | cultist | — (посох — заказать модель) | нарисовать |
| amos | Дед Эймос | civilian | — (кулаки) | нарисовать |
| baker_folk_a | Житель | civilian | — (кулаки) | нарисовать |
| baker_folk_b | Жительница | civilian | — (кулаки) | нарисовать |
| baker_folk_c | Девушка | civilian | — (кулаки) | нарисовать |
| baker_folk_d | Старик | civilian | — (кулаки) | нарисовать |
| baker_folk_e | Караванщица | civilian | — (кулаки) | нарисовать |
| baker_kid | Мальчишка | civilian | — (кулаки) | нарисовать |
| baker_kid_b | Девочка | civilian | — (кулаки) | нарисовать |
| hattie | Хэтти Мур | civilian | — (кулаки) | нарисовать |
| motel_kid | Мальчик | civilian | — (кулаки) | нарисовать |
| motel_mom | Женщина в номере 201 | civilian | — (кулаки) | нарисовать |
| oskar | Брат Оскар | civilian | — (кулаки) | нарисовать |
| roy | Рой | civilian | — (кулаки) | нарисовать |

## Барстоу — именные (1)

| ключ | имя | роль в бою | оружие | исходник |
|---|---|---|---|---|
| rose | Караванщица Роза | guard | pistol10 | нарисовать |

## Зайзикс — именные (11)

| ключ | имя | роль в бою | оружие | исходник |
|---|---|---|---|---|
| bath_pilgrim | Паломница | civilian | — (кулаки) | нарисовать |
| bath_pilgrim_b | Паломник | civilian | — (кулаки) | нарисовать |
| guest_widow | Вдова Харпер | civilian | — (кулаки) | нарисовать |
| gus | Смотритель Гас | civilian | — (кулаки) | нарисовать |
| healer_girl | Целительница Лоис | civilian | — (кулаки) | нарисовать |
| merchant_zz | Торговец Абдул | civilian | — (кулаки) | нарисовать |
| nurse_ava | Сестра Ава | civilian | — (кулаки) | нарисовать |
| pilgrim_hank | Паломник Хэнк | civilian | — (кулаки) | нарисовать |
| pilgrim_maria | Мария | civilian | — (кулаки) | нарисовать |
| pilgrim_timmy | Тимми | civilian | — (кулаки) | нарисовать |
| springer | Отец Кёртис Спрингер | civilian | — (кулаки) | нарисовать |

## Нидлс — именные (15)

| ключ | имя | роль в бою | оружие | исходник |
|---|---|---|---|---|
| billy | Стражник Билли | guard | pistol10 | нарисовать |
| barkeep_ned | Бармен Нед | civilian | — (кулаки) | нарисовать |
| captain_morrow | Капитан Эрли | civilian | — (кулаки) | нарисовать |
| drunk_vic | Пьяница Вик | civilian | — (кулаки) | нарисовать |
| fisher_joe | Рыбак Джо | civilian | — (кулаки) | нарисовать |
| fishmonger | Торговка Пег | civilian | — (кулаки) | нарисовать |
| gambler_lou | Картёжник Лу | civilian | — (кулаки) | нарисовать |
| kate | Мамаша Кейт | civilian | — (кулаки) | нарисовать |
| morrow_scout | Дозорный стражи | civilian | — (кулаки) | нарисовать |
| needles_girl | Лиззи | civilian | — (кулаки) | нарисовать |
| noa_runaway | Беглянка Ноа | civilian | — (кулаки) | нарисовать |
| preacher_eli | Проповедник Эли | civilian | — (кулаки) | нарисовать |
| river_guard | Стражник Лукьян | civilian | — (кулаки) | нарисовать |
| river_guard_off | Стражник | civilian | — (кулаки) | нарисовать |
| shopkeeper_rosa | Лавочница Роуз | civilian | — (кулаки) | нарисовать |

## Жители (data/folks.json) — 69

Все уникальные, по складу: adult 36, old 13, scav 10, kid 7, pilgrim 3.
В бою — мирные (кулаки, трусость); исходники рисовать все, по описанию в folks.json (поле bio/greet).

| локация | ключ | имя | склад |
|---|---|---|---|
| ruins | nyura | Огородница Нюра | adult |
| ruins | gosha | Лоточник Гоша Кривой | adult |
| ruins | lyokha | Старатель Лёха Тихий | scav |
| ruins | mila | Девочка Мила | kid |
| ruins | boris | Дед Борис Седой | old |
| ruins | fedya | Выпивоха Фёдор Сухой | adult |
| ruins | zina | Прачка Зина | adult |
| ruins | pashka | Бегунок Пашка Колесо | adult |
| ruins | tikhon | Охотник Тихон Кабан | scav |
| ruins | glasha | Певица Глаша | adult |
| ruins | ignat | Караульный Игнат Столб | adult |
| ruins | shura | Механичка Шура | adult |
| ruins | tasya | Повариха Тася | adult |
| fifteen_school | makar | Сторож Макар | old |
| fifteen_school | raya | Сирота Рая | kid |
| fifteen_school | vlas | Старатель Влас | scav |
| baker | dorin | Водовоз Дорин | adult |
| baker | luka | Хранитель Термометра Лука | adult |
| baker | agafya | Вдова Агафья | old |
| baker | dema | Мальчишка Дёма Жетон | kid |
| baker | klara | Охранница Клара Рык | scav |
| baker | evan | Брат-отступник Эван | pilgrim |
| baker | moisei | Часовщик Моисей | old |
| baker | lidiya | Письмоводительница Лидия | adult |
| baker_outskirts | savva | Гончар Савва | scav |
| baker_outskirts | ulyana | Нищенка Ульяна | old |
| baker_outskirts | timur | Беглый послушник Тимур | pilgrim |
| baker_outskirts | rita | Охотница Рита Змея | scav |
| baker_outskirts | yan | Радиолюбитель Ян | adult |
| baker_outskirts | kuzma | Могильщик Кузьма | old |
| zzyzx | gerda | Смотрительница пирса Герда | adult |
| zzyzx | kord | Фильтровщик Корд | adult |
| zzyzx | mirra | Банщица Мирра | adult |
| zzyzx | zakhar | Управляющий Захар | adult |
| zzyzx | tonya | Подавальщица Тоня | adult |
| zzyzx | bronya | Часовой Броня | scav |
| zzyzx | esfir | Знахарка Юдифь | old |
| zzyzx | pasha | Рыбак Паша Лещ | adult |
| zzyzx | stepan | Старый шахтёр Степан | old |
| zzyzx | dina | Девочка Дина-Лодочка | kid |
| zzyzx_hotel | irma | Горничная Ирма | adult |
| zzyzx_hotel | feliks | Коммивояжёр Феликс | adult |
| zzyzx_hotel | svetlana | Певица Светлана | adult |
| zzyzx_hotel | vitaliy | Постоялец Виталий | pilgrim |
| zzyzx_bath | tamara | Банщица Тамара | adult |
| zzyzx_bath | ignat_b | Истопник Ипполит | old |
| zzyzx_bath | polina | Прачка Полина | adult |
| needles | gavrila | Лодочник Гаврила | adult |
| needles | kate | Хозяйка склада Кейт Эрли | adult |
| needles | romka | Мальчишка Ромка | kid |
| needles | serafima | Женщина в сером платке | adult |
| needles | grisha | Матрос Гришка | scav |
| needles | ustin | Кузнец Устин | adult |
| needles | nastya | Прачка Настя | adult |
| needles | tikhon_n | Рыбак Лазарь-Слепой | old |
| needles | bogdan | Стражник Богдан | scav |
| needles | yulia | Торговка Юлия | adult |
| needles | vera_k | Вдова Вера Кольцова | old |
| needles | mitya | Мальчик-посыльный Митя | kid |
| needles | okhotnik_ya | Охотник на кроликов Ярослав | scav |
| needles_saloon | glafira | Барменша Глафира | adult |
| needles_saloon | kuzmich | Завсегдатай Кузьмич | old |
| needles_saloon | marta_n | Танцовщица Марта | adult |
| needles_saloon | yegor_n | Картёжник Егор | adult |
| needles_shop | dominika | Лавочница Доминика | adult |
| needles_shop | arkasha | Приказчик Аркаша | kid |
| needles_depot | leontiy | Начальник депо Леонтий | old |
| needles_depot | zhenya_d | Сцепщик Женя | adult |
| needles_depot | polya | Уборщица Поля | adult |

## Враги на картах акта I

Люди и гуманоиды — тем же конвейером; звери и роботы — отдельный разговор (свой скелет, `docs/enemies_plan.md`).

| id | имя |
|---|---|
| beetle | панцирный жук |
| rad_mutant | светящийся мутант |
| raider | рейдер |
| rat | крысюк |
| boss | Шрам |
| gang | бандит |
| cult_guard | страж Единства |
| feral | дикий гуль |
| ghoul_runner | бегун |
| radroach | радтаракан |
| ratman | крысолюд |
| ratman_boss | вожак крысолюдов |
| cultist | послушник |
| mutant | мутант-падальщик |
| joined | Сплетённый |
| river_lizard | речной ящер |
| raider_elite | рейдер в визоре |
| sniper | снайпер в капюшоне |

Плюс новые враги акта I из `docs/enemies_plan.md` (ratman_spitter, gas_firebug, ascended, grey_netter,
grey_archer, feral_marine, feral_conductor, holt_glowing, crypt_keeper…) — когда их нарисуют.

**Итого:** именных 68, жителей 69, типов врагов на картах 18.
