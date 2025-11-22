import asyncio
from sqlalchemy import select

# Нам нужно импортировать движок и модели из нашего основного приложения
from bot.db.engine import async_session_maker
from bot.db.models import Faculty, Major

# Данные для заполнения
# Структура: { 'название факультета': [ (название направления, макс. курсов), ... ] }
DATA = {
    "Институт информатики и кибернетики": [
        ("Прикладная математика и информатика", 4),
        ("Фундаментальная информатика и информационные технологии", 4),
        ("Программная инженерия", 4),
    ],
    "Юридический факультет": [
        ("Юриспруденция", 4),
        ("Судебная и прокурорская деятельность", 5),
    ],
    "Институт экономики и управления": [
        ("Экономика", 4),
        ("Менеджмент", 4),
        ("Государственное и муниципальное управление", 2),
    ],
    "Социологический факультет": [
        ("Социология", 4),
        ("Молодежная политика", 2)
    ]
}


async def fill_data():
    async with async_session_maker() as session:
        # Проходимся по каждому факультету в наших данных
        for faculty_name, majors in DATA.items():
            # Проверяем, существует ли уже такой факультет
            result = await session.execute(select(Faculty).where(Faculty.name == faculty_name))
            faculty = result.scalars().first()

            # Если не существует, создаем его
            if not faculty:
                faculty = Faculty(name=faculty_name)
                session.add(faculty)
                await session.flush()  # Используем flush, чтобы получить id до коммита
                print(f"Добавлен факультет: {faculty.name}")

            # Проходимся по каждому направлению для текущего факультета
            for major_name, max_courses in majors:
                # Проверяем, существует ли уже такое направление
                result = await session.execute(select(Major).where(Major.name == major_name))
                major = result.scalars().first()

                # Если не существует, создаем его и привязываем к факультету
                if not major:
                    major = Major(name=major_name, max_courses=max_courses, faculty_id=faculty.id)
                    session.add(major)
                    print(f"  -> Добавлено направление: {major.name}")

        # Сохраняем все изменения в базе данных
        await session.commit()
        print("\nНаполнение базы данных завершено.")


async def main():
    await fill_data()


if __name__ == '__main__':
    asyncio.run(main())