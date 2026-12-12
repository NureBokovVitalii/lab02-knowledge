---
tags: [специфікація, gherkin, user-story]
aliases: [acceptance criteria, Given When Then, Gherkin]
source: "Cucumber. Gherkin Reference. https://cucumber.io/docs/gherkin/reference/ Cohn M. User Stories Applied: For Agile Software Development. Addison-Wesley, 2004."
updated: 2026-12-12
---
# Критерії приймання та Gherkin

Критерії приймання (acceptance criteria) – умови, яким має відповідати реалізація історії, щоб її прийняли. Вони відповідають складнику Confirmation з нотатки [[User story]].

## Формат Given/When/Then

Популярний формат критеріїв – мова Gherkin інструменту Cucumber. Сценарій (Scenario) складається з кроків: Given – початковий стан, When – дія або подія, Then – очікуваний спостережуваний результат; And і But продовжують попередній крок. Сценарії групують у Feature; спільні передумови виносять у Background, а однакові сценарії з різними даними описують через Scenario Outline і таблицю Examples.

## Мовна підтримка

Gherkin має локалізовані ключові слова; для української мови на початку файла ставлять `# language: uk` і пишуть «Функціонал», «Сценарій», «Дано», «Коли», «Тоді».

## Практичні правила

Один сценарій перевіряє одну поведінку; кроки описують поведінку, а не натискання кнопок; значення в сценарії мають бути конкретними, а не «швидко» чи «зручно». Пов'язано з [[Характеристики якісної вимоги]] (перевірюваність).
