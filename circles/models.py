from django.db import models
from django.conf import settings

class Circle(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="circles_owned",
    )
    members = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        through="CircleMembership",
        through_fields=("circle", "user"),
        blank=True,
        related_name="circles_joined",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    MAX_MEMBERS = 3

    class Meta:
        ordering = ["-created_at"]

    def add_member(self, user):
        if self.members.filter(pk=user.pk).exists():
            raise ValueError(f"{user} is already a member of {self.name}.")
        if self.members.count() >= self.MAX_MEMBERS:
            raise ValueError(f"{self.name} is full (max {self.MAX_MEMBERS} members).")
        CircleMembership.objects.create(circle=self, user=user)

    def remove_member(self, user):
        CircleMembership.objects.filter(circle=self, user=user).delete()

    def __str__(self):
        return self.name


class CircleMembership(models.Model):
    circle = models.ForeignKey(Circle, on_delete=models.CASCADE, related_name="memberships")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="circle_memberships",
    )
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["circle", "user"], name="unique_circle_user")
        ]
        ordering = ["joined_at"]

    def __str__(self):
        return f"{self.user} in {self.circle}"


class Post(models.Model):
    circle = models.ForeignKey(Circle, on_delete=models.CASCADE, related_name="posts")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="posts",
    )
    title = models.CharField(max_length=200, blank=True)
    content = models.TextField()
    media_url = models.URLField(max_length=500, null=True, blank=True)
    is_private = models.BooleanField(default=False)
    expires_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def is_expired(self):
        from django.utils import timezone
        return self.expires_at is not None and self.expires_at < timezone.now()

    def __str__(self):
        return self.title or self.content[:50]


class PostReminder(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="reminders")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="post_reminders",
    )
    remind_at = models.DateTimeField()
    message = models.TextField(blank=True)

    class Meta:
        ordering = ["remind_at"]

    def __str__(self):
        return f"Remind {self.user} about {self.post} at {self.remind_at}"


class Reaction(models.Model):
    EMOJIS = [
    ("like", "👍"), ("love", "❤️"), ("laugh", "😂"), ("wow", "😮"), ("sad", "😢"), ("angry", "😡"),
    # --- more ---
    ("dislike", "👎"), ("heart eyes", "😍"), ("kiss", "😘"), ("hug", "🤗"), ("blush", "😊"), ("cool", "😎"), ("thinking", "🤔"), ("shrug", "🤷"),
    ("eyeroll", "🙄"), ("fire", "🔥"), ("clap", "👏"), ("pray", "🙏"), ("sparkles", "✨"), ("broken heart", "💔"),
    ("scream", "😱"), ("sweat smile", "😅"), ("facepalm", "🤦"), ("smirk", "😏"), ("wink tongue", "😜"), ("tired", "😫"), ("weary", "😩"), ("confused", "😕"), ("worried", "😟"),
    ("flushed", "😳"), ("hushed", "😯"), ("astonished", "😲"), ("disappointed", "😞"), ("sob", "😭"), ("pleading", "🥺"), ("holding back tears", "🥹"), ("rage symbols", "🤬"),
    ("angry face", "😠"), ("steam from nose", "😤"), ("anger symbol", "💢"), ("white heart", "🤍"), ("purple heart", "💜"), ("growing heart", "💗"),
    ("sparkling heart", "💖"), ("heart hands", "🫶"), ("kiss mark", "💋"), ("eyes", "👀"), ("pointing up", "☝️"),
    ("wave", "👋"), ("high five", "🙌"), ("OK hand", "👌"), ("crossed fingers", "🤞"), ("muscle", "💪"), ("victory", "✌️"),
    ("pray hands", "🙏"), ("celebrate", "🥳"), ("party popper", "🎉"), ("tada", "🎊"),  ("gift", "🎁"), ("balloon", "🎈"),
    ("cake", "🎂"), ("champagne", "🥂"), ("coffee", "☕"), ("pizza", "🍕"), ("taco", "🌮"),  ("hamburger", "🍔"),  ("ice cream", "🍦"),
    ("chocolate bar", "🍫"),
    ("cookie", "🍪"),
    ("watermelon", "🍉"),
    ("grapes", "🍇"),
    ("strawberry", "🍓"),
    ("apple", "🍎"),
    ("banana", "🍌"),
    ("orange", "🍊"),
    ("lemon", "🍋"),
    ("peach", "🍑"),
    ("pineapple", "🍍"),
    ("avocado", "🥑"),
    ("bread", "🍞"),
    ("cheese", "🧀"),
    ("egg", "🥚"),
    ("hot pepper", "🌶️"),
    ("corn", "🌽"),
    ("carrot", "🥕"),
    ("broccoli", "🥦"),
    ("mushroom", "🍄"),
    ("popcorn", "🍿"),
    ("dumpling", "🥟"),
    ("onigiri", "🍙"),
    ("oden", "🍢"),
    ("shaved ice", "🍧"),
    ("dango", "🍡"),
    ("custard", "🍮"),
    ("honey pot", "🍯"),
    ("baby bottle", "🍼"),
    ("fork and knife", "🍴"),
    ("plate with fork and knife", "🍽️"),
    ("tea", "🍵"),
    ("sake", "🍶"),
    ("beer mug", "🍺"),
    ("cocktail", "🍸"),
    ("tropical drink", "🍹"),
    ("beer mugs", "🍻"),
    ("ice cube", "🧊"),
    ("chopsticks", "🥢"),
    ("dog", "🐶"),
    ("cat", "🐱"),
    ("mouse", "🐭"),
    ("hamster", "🐹"),
    ("rabbit", "🐰"),
    ("fox", "🦊"),
    ("bear", "🐻"),
    ("panda", "🐼"),
    ("koala", "🐨"),
    ("tiger", "🐯"),
    ("lion", "🦁"),
    ("cow", "🐮"),
    ("pig", "🐷"),
    ("frog", "🐸"),
    ("snake", "🐍"),
    ("horse", "🐴"),
    ("unicorn", "🦄"),
    ("deer", "🦌"),
    ("camel", "🐫"),
    ("giraffe", "🦒"),
    ("elephant", "🐘"),
    ("rhinoceros", "🦏"),
    ("dinosaur", "🦕"),
    ("turtle", "🐢"),
    ("lizard", "🦎"),
    ("swan", "🦢"),
    ("penguin", "🐧"),
    ("duck", "🦆"),
    ("eagle", "🦅"),
    ("owl", "🦉"),
    ("bat", "🦇"),
    ("shark", "🦈"),
    ("whale", "🐳"),
    ("dolphin", "🐬"),
    ("octopus", "🐙"),
    ("squid", "🦑"),
    ("crab", "🦀"),
    ("shrimp", "🦐"),
    ("butterfly", "🦋"),
    ("bee", "🐝"),
    ("ant", "🐜"),
    ("ladybug", "🐞"),
    ("spider", "🕷️"),
    ("scorpion", "🦂"),
    ("snail", "🐌"),
    ("sun", "☀️"),
    ("moon", "🌙"),
    ("star", "⭐"),
    ("sparkle", "✨"),
    ("cloud", "☁️"),
    ("rainbow", "🌈"),
    ("snowflake", "❄️"),
    ("fire", "🔥"),
    ("droplet", "💧"),
    ("ocean", "🌊"),
    ("mountain", "⛰️"),
    ("volcano", "🌋"),
    ("tree", "🌳"),
    ("palm tree", "🌴"),
    ("cactus", "🌵"),
    ("cherry blossom", "🌸"),
    ("rose", "🌹"),
    ("tulip", "🌷"),
    ("sunflower", "🌻"),
    ("maple leaf", "🍁"),
    ("fallen leaf", "🍂"),
    ("leaves", "🍃"),
    ("seedling", "🌱"),
    ("ear of rice", "🌾"),
    ("herb", "🌿"),
    ("shamrock", "☘️"),
    ("four leaf clover", "🍀"),
    ("hibiscus", "🌺"),
    ("mushroom", "🍄"),
    ("chestnut", "🌰"),
    ("crystal ball", "🔮"),
    ("comet", "☄️"),
    ("shooting star", "🌠"),
    ("milky way", "🌌"),
    ("globe", "🌍"),
    ("globe Europe-Africa", "🌍"),
    ("globe Americas", "🌎"),
    ("globe Asia-Australia", "🌏"),
    ("new moon", "🌑"),
    ("full moon", "🌕"),
    ("first quarter moon", "🌓"),
    ("last quarter moon", "🌗"),
    ("new moon face", "🌚"),
    ("full moon face", "🌝"),
    ("sun with face", "🌞"),
    ("moon with face", "🌛"),
    ("star with face", "🌟"),
    ("dizzy star", "💫"),
    ("comet face", "☄️"),
    ("cloud with lightning", "🌩️"),
    ("cloud with rain", "🌧️"),
    ("cloud with snow", "🌨️"),
    ("cloud with lightning and rain", "⛈️"),
    ("tornado", "🌪️"),
    ("fog", "🌫️"),
    ("wind face", "🌬️"),
    ("hot dog", "🌭"),
    ("taco", "🌮"),
    ("burrito", "🌯"),
    ("steamed bun", "🥟"),
    ("pot of food", "🍲"),
    ("bowl with spoon", "🥣"),
    ("green salad", "🥗"),
    ("takeout box", "🥡"),
    ("chopsticks", "🥢"),
    ("sushi", "🍣"),
    ("fish cake", "🍥"),
    ("ice cream", "🍨"),
    ("shaved ice", "🍧"),
    ("birthday cake", "🎂"),
    ("shortcake", "🍰"),
    ("custard", "🍮"),
    ("honey pot", "🍯"),
    ("apple pie", "🥧"),
    ("pretzel", "🥨"),
    ("popcorn", "🍿"),
    ("avocado", "🥑"),
    ("cucumber", "🥒"),
    ("bread", "🍞"),
    ("cracker", "🥨"),
    ("cheese wedge", "🧀"),
    ("egg", "🥚"),
    ("cooking", "🍳"),
    ("bacon", "🥓"),
    ("pancakes", "🥞"),
    ("poultry leg", "🍗"),
    ("meat on bone", "🍖"),
    ("hot dog", "🌭"),
    ("sandwich", "🥪"),
    ("canned food", "🥫"),
    ("stuffed flatbread", "🥙"),
    ("flatbread", "🫓"),
    ("tamale", "🫔"),
    ("fondue", "🫕"),
    ("leafy green", "🥬"),
    ("eggplant", "🍆"),
    ("tomato", "🍅"),
    ("roasted eggplant", "🍆"),
    ("broccoli", "🥦"),
    ("carrot", "🥕"),
    ("corn", "🌽"),
    ("ear of corn", "🌽"),
    ("potato", "🥔"),
    ("avocado", "🥑"),
    ("mushroom", "🍄"),
    ("peanuts", "🥜"),
    ("chestnut", "🌰"),
    ("peach", "🍑"),
    ("cherries", "🍒"),
    ("strawberry", "🍓"),
    ("kiwi", "🥝"),
    ("tomato", "🍅"),
    ("coconut", "🥥"),
    ("banana", "🍌"),
    ("pineapple", "🍍"),
    ("mango", "🥭"),
    ("grapes", "🍇"),
    ("melon", "🍈"),
    ("watermelon", "🍉"),
    ("tangerine", "🍊"),
    ("lemon", "🍋"),
    ("lime", "🍋‍🟩"),
    ("coconut", "🥥"),
    ("apple", "🍎"),
    ("green apple", "🍏"),
    ("pear", "🍐"),
    ("peach", "🍑"),
    ("plum", "🍑"),
    ("cherry", "🍒"),
    ("strawberry", "🍓"),
    ("kiwi fruit", "🥝"),
    ("tomato", "🍅"),
    ("avocado", "🥑"),
    ("cucumber", "🥒"),
    ("bell pepper", "🫑"),
    ("olive", "🫒"),
    ("potato", "🥔"),
    ("carrot", "🥕"),
    ("corn", "🌽"),
    ("ear of rice", "🌾"),
    ("peanuts", "🥜"),
    ("beans", "🫘"),
    ("bread", "🍞"),
    ("croissant", "🥐"),
    ("pretzel", "🥨"),
    ("baguette", "🥖"),
    ("pancakes", "🥞"),
    ("waffle", "🧇"),
    ("cheese wedge", "🧀"),
    ("meat on bone", "🍖"),
    ("poultry leg", "🍗"),
    ("ribs", "🍖"),
    ("cut of meat", "🥩"),
    ("bacon", "🥓"),
    ("sausage", "🌭"),
    ("egg", "🥚"),
    ("cooking", "🍳"),
    ("shallow pan of food", "🥘"),
    ("pot of food", "🍲"),
    ("bowl with spoon", "🥣"),
    ("green salad", "🥗"),
    ("popcorn", "🍿"),
    ("avocado", "🥑"),
    ("cucumber", "🥒"),
    ("bread", "🍞"),
    ("cracker", "🥨"),
    ("cheese wedge", "🧀"),
    ("egg", "🥚"),
    ("cooking", "🍳"),
    ("bacon", "🥓"),
    ("pancakes", "🥞"),
    ("waffle", "🧇"),
    ("poultry leg", "🍗"),
    ("meat on bone", "🍖"),
    ("hot dog", "🌭"),
    ("sandwich", "🥪"),
    ("canned food", "🥫"),
    ("stuffed flatbread", "🥙"),
    ("flatbread", "🫓"),
    ("tamale", "🫔"),
    ("fondue", "🫕"),
    ("leafy green", "🥬"),
    ("eggplant", "🍆"),
    ("tomato", "🍅"),
    ("broccoli", "🥦"),
    ("carrot", "🥕"),
    ("corn", "🌽"),
    ("potato", "🥔"),
    ("avocado", "🥑"),
    ("mushroom", "🍄"),
    ("peanuts", "🥜"),
    ("chestnut", "🌰"),
]   

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reactions",
    )
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="reactions")
    reaction_type = models.CharField(max_length=255, choices=EMOJIS)
    reacted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "post"], name="one_reaction_per_user_post")
        ]
        ordering = ["-reacted_at"]

    def __str__(self):
        return f"{self.user} → {self.reaction_type} on {self.post}"


class Comment(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="comments",
    )
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="comments")
    content = models.TextField()
    commented_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["commented_at"]

    def __str__(self):
        return f"{self.user} commented on {self.post}"   