from sqlalchemy.orm import Session
from app.models.user import User
from app.models.destination import Category, Destination, Review
from app.models.order import PromoCode
from app.models.support import SupportTicket, SupportMessage
from app.security import hash_password


def seed_database(db: Session) -> None:
    if db.query(Category).count() > 0:
        return

    admin_user = User(
        email="admin@skypath.kz",
        full_name="Администратор",
        hashed_password=hash_password("admin123"),
        role="admin",
        phone="+7 (7172) 55-04-20",
        telegram="@skypath_support",
        social_link="https://t.me/skypath_support",
        city="Астана",
    )
    demo_user = User(
        email="tourist@skypath.kz",
        full_name="Айгерим Садвакасова",
        hashed_password=hash_password("user123"),
        role="user",
        avatar_url="/static/images/avatar_aigerim.svg",
        phone="+7 (701) 482-19-35",
        telegram="@aigerim_sadv",
        social_link="https://t.me/aigerim_sadv",
        city="Кокшетау",
    )
    user_timur = User(
        email="timur.k@mail.kz",
        full_name="Тимур Касымов",
        hashed_password=hash_password("user123"),
        role="user",
        avatar_url="/static/images/avatar_timur.svg",
        phone="+7 (705) 910-44-12",
        telegram="@timur_kasymov",
        city="Алматы",
    )
    user_elena = User(
        email="elena.voronova@inbox.kz",
        full_name="Елена Воронова",
        hashed_password=hash_password("user123"),
        role="user",
        avatar_url="/static/images/avatar_elena.svg",
        phone="+7 (777) 321-88-09",
        telegram="@elena_voronova",
        city="Астана",
    )
    db.add_all([admin_user, demo_user, user_timur, user_elena])
    db.flush()

    promos = [
        PromoCode(code="TRAVEL2026", discount_percent=10, is_active=True),
        PromoCode(code="WELCOME15", discount_percent=15, is_active=True),
        PromoCode(code="KZTOUR20", discount_percent=20, is_active=True),
    ]
    db.add_all(promos)

    categories_data = [
        Category(name="Экотуризм и горы", slug="eco-mountains", icon="mountain", description="Треккинг, заповедники, кристальные озёра и горные вершины"),
        Category(name="Пляжный отдых", slug="beach-resorts", icon="sun", description="Тёплое море, побережье и курортные отели"),
        Category(name="Экскурсионные туры", slug="excursions", icon="landmark", description="Исторические города, архитектура и культурное наследие"),
        Category(name="Горнолыжные курорты", slug="ski-resorts", icon="snowflake", description="Снежные трассы, альпийские шале и зимний отдых"),
        Category(name="Гастро и винные туры", slug="gastro-tours", icon="utensils", description="Авторская кухня, дегустации и кулинарные традиции мира"),
        Category(name="Островной релакс", slug="islands", icon="compass", description="Уединённые острова, спа-курорты и дайвинг"),
    ]
    db.add_all(categories_data)
    db.flush()

    cat_map = {c.slug: c.id for c in categories_data}

    destinations = [
        Destination(
            title="Боровое: Жемчужина Казахстана",
            country="Казахстан",
            city="Бурабай",
            category_id=cat_map["eco-mountains"],
            season="summer",
            difficulty="easy",
            duration_days=4,
            price=85000,
            available_slots=25,
            rating=4.9,
            is_featured=True,
            image_url="/static/images/dest_borovoe.svg",
            description="Четырёхдневный оздоровительный и экскурсионный тур по национальному парку Бурабай: скала Окжетпес, поляна Абылай-хана, прогулки по озеру Боровое и конные маршруты в сосновом бору.",
            itinerary="День 1: Заезд, обзорная прогулка по набережной.\nДень 2: Восхождение на гору Болектау и поляна Абылай-хана.\nДень 3: Прогулка на катере мимо скалы Жумбактас и спа-отдых.\nДень 4: Свободное время и выезд.",
            included="Проживание в эко-отеле 4*, завтраки, экскурсии с гидом, трансфер",
        ),
        Destination(
            title="Алтай: Треккинг к подножию Белухи",
            country="Казахстан",
            city="Катон-Карагай",
            category_id=cat_map["eco-mountains"],
            season="summer",
            difficulty="active",
            duration_days=7,
            price=195000,
            available_slots=12,
            rating=4.9,
            is_featured=True,
            image_url="/static/images/dest_altai.svg",
            description="Путешествие по Восточному Казахстану: Рахмановские ключи, водопад Кокколь, кедровая тайга и панорамы высочайшей вершины Алтая.",
            itinerary="День 1–2: Переезд в Катон-Карагай, акклиматизация.\nДень 3–5: Радиальные выходы к озёрам и водопаду Кокколь.\nДень 6: Термальные источники.\nДень 7: Возвращение в Усть-Каменогорск.",
            included="Трансфер на внедорожниках, проживание в гостевых домах и кемпинге, трёхразовое питание, страховка",
        ),
        Destination(
            title="Каппадокия: Рассвет на воздушных шарах",
            country="Турция",
            city="Гёреме",
            category_id=cat_map["excursions"],
            season="spring",
            difficulty="easy",
            duration_days=5,
            price=340000,
            available_slots=18,
            rating=4.8,
            is_featured=True,
            image_url="/static/images/dest_cappadocia.svg",
            description="Долины Каппадокии, пещерные отели с панорамными террасами, подземный город Деринкую и утренний полёт на воздушном шаре.",
            itinerary="День 1: Прилёт, заселение в бутик-отель в скале.\nДень 2: Утренний полёт на шаре, Красный тур.\nДень 3: Подземный город и долина Ихлара.\nДень 4: Гончарная мастерская в Аваносе.\nДень 5: Трансфер в аэропорт.",
            included="Авиаперелёт, бутик-отель, завтраки, экскурсионная программа",
        ),
        Destination(
            title="Шымбулак и Заилийский Алатау",
            country="Казахстан",
            city="Алматы",
            category_id=cat_map["ski-resorts"],
            season="winter",
            difficulty="moderate",
            duration_days=5,
            price=165000,
            available_slots=20,
            rating=4.8,
            is_featured=True,
            image_url="/static/images/dest_shymbulak.svg",
            description="Зимний горнолыжный тур на курорт Шымбулак и высокогорный каток Медеу. Трассы различного уровня сложности на высоте 3200 метров.",
            itinerary="День 1: Прибытие в Алматы, вечерняя прогулка.\nДень 2–4: Катание на трассах Шымбулака, ски-пасс включён.\nДень 5: Каток Медеу и вылет домой.",
            included="Отель у подножия гор, ски-пасс на 3 дня, завтраки, трансфер",
        ),
        Destination(
            title="Бали: Убуд, рисовые террасы и океан",
            country="Индонезия",
            city="Убуд / Нуса-Дуа",
            category_id=cat_map["islands"],
            season="all_year",
            difficulty="easy",
            duration_days=10,
            price=620000,
            available_slots=14,
            rating=4.9,
            is_featured=False,
            image_url="/static/images/dest_bali.svg",
            description="Комбинированный тур по острову Бали: 5 дней в культурном центре Убуд среди тропических лесов и водопадов, затем 5 дней на побережье Индийского океана.",
            itinerary="День 1–5: Храмы Убуда, террасы Тегаллаланг, вулкан Батур.\nДень 6–10: Пляжи Нуса-Дуа, сёрфинг, закат в храме Улувату.",
            included="Перелёт, виллы и отель 5*, завтраки, 3 экскурсии, индивидуальный трансфер",
        ),
        Destination(
            title="Грузия: Тбилиси, Кахетия и Казбеги",
            country="Грузия",
            city="Тбилиси",
            category_id=cat_map["gastro-tours"],
            season="autumn",
            difficulty="easy",
            duration_days=6,
            price=290000,
            available_slots=22,
            rating=4.9,
            is_featured=False,
            image_url="/static/images/dest_georgia.svg",
            description="Исторический центр Тбилиси, кулинарные мастер-классы, винные погреба Алазанской долины и панорамы Главного Кавказского хребта.",
            itinerary="День 1–2: Старый Тбилиси и Мцхета.\nДень 3–4: Винный тур в Кахетию и Сигнахи.\nДень 5: Военно-Грузинская дорога и Степанцминда.\nДень 6: Сувенирный рынок и вылет.",
            included="Перелёт, отель в центре Тбилиси, завтраки, 3 дегустации и ужин",
        ),
        Destination(
            title="Анталья: Семейный отдых на Средиземноморье",
            country="Турция",
            city="Белек",
            category_id=cat_map["beach-resorts"],
            season="summer",
            difficulty="easy",
            duration_days=7,
            price=380000,
            available_slots=30,
            rating=4.7,
            is_featured=False,
            image_url="/static/images/dest_antalya.svg",
            description="Курортный отдых первой береговой линии с системой Ultra All Inclusive, хвойным парком и морской прогулкой вдоль побережья.",
            itinerary="День 1: Прилёт и заселение в курортный комплекс.\nДень 2–6: Пляжный отдых, спа, экскурсия в античный город Перге.\nДень 7: Вылет.",
            included="Чартерный перелёт, отель 5* Ultra All Inclusive, трансфер, страховка",
        ),
        Destination(
            title="Швейцарские Альпы: Церматт и Маттерхорн",
            country="Швейцария",
            city="Церматт",
            category_id=cat_map["ski-resorts"],
            season="winter",
            difficulty="moderate",
            duration_days=7,
            price=890000,
            available_slots=8,
            rating=5.0,
            is_featured=False,
            image_url="/static/images/dest_alps.svg",
            description="Путешествие на панорамном поезде «Ледниковый экспресс» в альпийский курорт Церматт с видом на вершину Маттерхорн.",
            itinerary="День 1: Прилёт в Цюрих, переезд в Церматт.\nДень 2–5: Горнолыжные трассы и подъёмник Горнерграт.\nДень 6: Прогулка по Цюриху.\nДень 7: Вылет.",
            included="Авиаперелёт, альпийское шале 4*, Swiss Travel Pass, завтраки",
        ),
        Destination(
            title="Италия: Рим, Флоренция и Тоскана",
            country="Италия",
            city="Рим / Флоренция",
            category_id=cat_map["excursions"],
            season="spring",
            difficulty="easy",
            duration_days=8,
            price=560000,
            available_slots=15,
            rating=4.8,
            is_featured=False,
            image_url="/static/images/dest_italy.svg",
            description="Культурно-экскурсионный маршрут по Италии: архитектура античного Рима, галерея Уффици во Флоренции и загородные поместья Тосканы.",
            itinerary="День 1–4: Рим и Ватикан.\nДень 5–7: Флоренция, Сиена и тосканские винодельни.\nДень 8: Вылет из Рима.",
            included="Перелёт, отели 4*, скоростные поезда между городами, завтраки, экскурсии",
        ),
        Destination(
            title="Мальдивы: Лагуны атолла Баа",
            country="Мальдивы",
            city="Атолл Баа",
            category_id=cat_map["islands"],
            season="all_year",
            difficulty="easy",
            duration_days=7,
            price=950000,
            available_slots=10,
            rating=5.0,
            is_featured=False,
            image_url="/static/images/dest_maldives.svg",
            description="Лагуны биосферного заповедника ЮНЕСКО, снорклинг на коралловых рифах и уединённые пляжные виллы с панорамным видом на океан.",
            itinerary="День 1: Прилёт в Мале и трансфер на гидросамолёте.\nДень 2–6: Отдых на вилле, морские прогулки, спа-программы.\nДень 7: Возвращение в Мале.",
            included="Перелёт, гидросамолёт, пляжная вилла, питание Full Board",
        ),
        Destination(
            title="Иссык-Куль: Горные ущелья и озёрный бриз",
            country="Кыргызстан",
            city="Чолпон-Ата",
            category_id=cat_map["beach-resorts"],
            season="summer",
            difficulty="easy",
            duration_days=5,
            price=110000,
            available_slots=28,
            rating=4.7,
            is_featured=False,
            image_url="/static/images/dest_issykul.svg",
            description="Летний отдых на высокогорном озере Иссык-Куль с выездами в Григорьевское и Семёновское ущелья и термальные источники.",
            itinerary="День 1: Прибытие, размещение в отеле.\nДень 2–3: Пляжный отдых и прогулка на теплоходе.\nДень 4: Экскурсия в ущелья Тянь-Шаня.\nДень 5: Выезд.",
            included="Комфортабельный трансфер, проживание, трёхразовое питание, экскурсия",
        ),
        Destination(
            title="Япония: Токио, Киото и гора Фудзи",
            country="Япония",
            city="Токио / Киото",
            category_id=cat_map["gastro-tours"],
            season="autumn",
            difficulty="moderate",
            duration_days=9,
            price=820000,
            available_slots=10,
            rating=4.9,
            is_featured=False,
            image_url="/static/images/dest_japan.svg",
            description="Сочетание мегаполиса Токио и исторических кварталов Киото в осенний сезон момидзи. Чайная церемония, гастрономические туры и виды на Фудзи.",
            itinerary="День 1–4: Токио, Асакуса, Сибуя и гастротур.\nДень 5: Поездка к озеру Кавагутико у горы Фудзи.\nДень 6–8: Киото, бамбуковый лес Арасияма.\nДень 9: Вылет.",
            included="Авиаперелёт, отели 4*, проездной JR Pass на синкансэн, завтраки, гид",
        ),
    ]
    db.add_all(destinations)
    db.flush()

    reviews = [
        Review(
            destination_id=destinations[0].id,
            user_id=demo_user.id,
            rating=5,
            comment="Безупречная организация поездки в Бурабай. Проживание прямо у соснового леса, чёткий тайминг экскурсий и продуманный трансфер без задержек.",
        ),
        Review(
            destination_id=destinations[2].id,
            user_id=user_timur.id,
            rating=5,
            comment="Полёт на воздушном шаре в Каппадокии прошёл на высшем уровне. Очень удобно, что через планировщик можно заранее собрать все этапы маршрута и зафиксировать цену.",
        ),
        Review(
            destination_id=destinations[3].id,
            user_id=user_elena.id,
            rating=5,
            comment="Отличный зимний выезд на Шымбулак. Ски-пассы и трансфер от отеля были подготовлены заранее, менеджеры всегда на связи.",
        ),
        Review(
            destination_id=destinations[5].id,
            user_id=demo_user.id,
            rating=5,
            comment="Маршрут по Грузии превзошёл ожидания: исторический центр Тбилиси, поездка в Кахетию и виды на Казбеги. Рекомендую сервис для семейных и деловых поездок.",
        ),
    ]
    db.add_all(reviews)
    db.flush()

    welcome_ticket = SupportTicket(
        user_id=demo_user.id,
        initiated_by="admin",
        subject="Персональное сопровождение и консультация по маршрутам",
        status="answered",
    )
    db.add(welcome_ticket)
    db.flush()

    welcome_msg = SupportMessage(
        ticket_id=welcome_ticket.id,
        sender_id=admin_user.id,
        sender_role="admin",
        sender_name="Служба поддержки SkyPath",
        body="Здравствуйте, Айгерим! Если у вас возникнут вопросы по датам вылета, трансферу или оформлению группового бронирования, вы можете написать нам прямо в этом диалоге.",
        is_read_by_user=False,
        is_read_by_admin=True,
    )
    db.add(welcome_msg)
    db.commit()
