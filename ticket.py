import discord
from discord.ext import commands
import random
import datetime

intents = discord.Intents.default()
intents.message_content = True
intents.members = True
intents.presences = True

bot = commands.Bot(command_prefix="!", intents=intents)

# 🛠️ حذف أمر الـ help الافتراضي لمنع التصادم
bot.remove_command('help')

# ====================================================
# ⚙️ الإعدادات (تأكد من صحة المعرفات وسيرفرك)
# ====================================================
CATEGORY_ID = 1512722492563652609  # أيدي الفئة الخاصة بالتكتات
ACCEPTED_ROLE_ID = 1512722492563652609  # أيدي الرتبة المراد إعطاؤها عند القبول (𝕄𝕀◠Mystery teams)
BOT_TOKEN = 'MTUxMzU1MjkwOTE5Mzg0Mjg1MQ.G8n02c.qSjDYEQcEsuP2nqmwALRkv3h01KZYkSU8I4qVk'

# 1. رتب الدعم الفني ونشر الإعلانات (8 رتب)
SUPPORT_ROLES = [
    1511419146573971620,
    1513547178738450503,
    1512551327731941506,
    1511419146586292281,
    1513569629711241307,
    1513568679248531497,
    1511419146586292282,
    1512549543785529545
]

# 2. رتب إدارة التقديم التي تستطيع (رؤية التكت) (رتبتين)
ADMIN_ROLES = [
    1512549543785529545,
    1511419146586292282
]

# 👑 الرتبة الوحيدة المسموح لها بالقبول والرفض بالضغط على الأزرار
DECISION_ROLE_ID = 1512549543785529545
# ====================================================

@bot.event
async def on_ready():
    print(f"=== تم تشغيل البوت بنجاح باسم: {bot.user} ===")

# --- امر المساعدة لعرض كل الأوامر المتاحة ---
@bot.command(name="help")
async def help_command(ctx):
    embed = discord.Embed(
        title="📋 قائمة أوامر البوت المتاحة",
        description="هنا تجد جميع الأوامر التي تعمل في البوت حالياً:",
        color=discord.Color.gold()
    )
    embed.add_field(name="`!setup-tickets`", value="لإرسال لوحة (الدعم الفني ونشر الإعلان) في السهم المنسدل.", inline=False)
    embed.add_field(name="`!setup-apply`", value="لإرسال لوحة (التقديم على الإدارة) المنفصلة بزر خاص.", inline=False)
    embed.add_field(name="`!help`", value="لعرض هذه القائمة الإرشادية.", inline=False)
    embed.set_footer(text=f"طلب بواسطة: {ctx.author.name}")
    await ctx.send(embed=embed)

# --- نافذة سبب فتح تكت دعم فني (Modal) ---
class TechSupportModal(discord.ui.Modal, title="سبب فتح تكت الدعم الفني"):
    reason = discord.ui.TextInput(label="اكتب سبب المشكلة أو الاستفسار هنا:", style=discord.TextStyle.long, required=True, placeholder="اكتب بالتفصيل لمساعدتك بشكل أسرع...")

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        guild = interaction.guild
        member = interaction.user
        category = guild.get_channel(CATEGORY_ID)
        random_code = random.randint(1000, 9999)

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            member: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True)
        }
        for role_id in SUPPORT_ROLES:
            role = guild.get_role(role_id)
            if role:
                overwrites[role] = discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True)

        channel = await guild.create_text_channel(name=f"tech-{random_code}", category=category, overwrites=overwrites)
        
        embed = discord.Embed(title="🛠️ تكت دعم فني جديد", color=discord.Color.orange())
        embed.add_field(name="👤 صاحب التكت:", value=member.mention, inline=True)
        embed.add_field(name="📝 السبب المذكور:", value=self.reason.value, inline=False)
        
        view = TicketControlView(applicant_id=member.id, ticket_type="support")
        await channel.send(content=f"مرحباً بك {member.mention}، سيقوم أحد المسؤولين المستلمين بالرد عليك قريباً.", embed=embed, view=view)
        await interaction.followup.send(f"✅ تم إنشاء تكت الدعم الفني الخاص بك: {channel.mention}", ephemeral=True)

# --- أزرار التحكم داخل التكتات (استلام / تغيير دور / قبول / رفض / مسح) ---
class TicketControlView(discord.ui.View):
    def __init__(self, applicant_id: int, ticket_type: str):
        super().__init__(timeout=None)
        self.applicant_id = applicant_id
        self.ticket_type = ticket_type
        self.claimed_by = None  
        self.member_can_talk = True

        if self.ticket_type != "apply":
            self.remove_item(self.accept_apply)
            self.remove_item(self.reject_apply)

    def has_permission(self, user, guild):
        if user.guild_permissions.administrator:
            return True
        allowed_ids = ADMIN_ROLES if self.ticket_type == "apply" else SUPPORT_ROLES
        return any(role.id in allowed_ids for role in user.roles)

    @discord.ui.button(label="استلام التكت 🤝", style=discord.ButtonStyle.success, custom_id="claim_ticket", row=0)
    async def claim(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not self.has_permission(interaction.user, interaction.guild):
            return await interaction.response.send_message("⚠️ عذراً، ليس لديك الصلاحية لاستلام هذا النوع من التذاكر!", ephemeral=True)

        if self.claimed_by is not None:
            return await interaction.response.send_message(f"⚠️ تم استلام هذا التكت بالفعل.", ephemeral=True)

        self.claimed_by = interaction.user.id
        button.disabled = True
        button.label = f"مستلم بواسطة {interaction.user.name} ✔️"

        guild = interaction.guild
        channel = interaction.channel
        member = guild.get_member(self.applicant_id)

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            interaction.user: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True)
        }
        if member:
            overwrites[member] = discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True)
            
        allowed_ids = ADMIN_ROLES if self.ticket_type == "apply" else SUPPORT_ROLES
        for role_id in allowed_ids:
            role = guild.get_role(role_id)
            if role:
                overwrites[role] = discord.PermissionOverwrite(view_channel=True, send_messages=False, read_message_history=True)

        await channel.edit(overwrites=overwrites)
        await interaction.response.edit_message(view=self)
        await channel.send(f"🤝 تم استلام التكت بواسطة {interaction.user.mention}. الآن يمكنه التحدث معك ومتابعة طلبك.")

    @discord.ui.button(label="تغيير الدور 🔄", style=discord.ButtonStyle.primary, custom_id="toggle_role_ticket", row=0)
    async def toggle_role(self, interaction: discord.Interaction, button: discord.ui.Button):
        if self.claimed_by is None:
            return await interaction.response.send_message("⚠️ يجب استلام التكت أولاً لتتمكن من تغيير الأدوار وقفل الشات!", ephemeral=True)
        
        if interaction.user.id != self.claimed_by:
            return await interaction.response.send_message("⚠️ فقط الإداري المستلم للتكت يمتلك صلاحية تغيير الدور وقفل الشات!", ephemeral=True)

        guild = interaction.guild
        channel = interaction.channel
        member = guild.get_member(self.applicant_id)

        if not member:
            return await interaction.response.send_message("❌ لم يتم العثور على صاحب التكت في السيرفر.", ephemeral=True)

        if self.member_can_talk:
            await channel.set_permissions(member, view_channel=True, send_messages=False, read_message_history=True)
            self.member_can_talk = False
            await interaction.response.send_message("🔒 تم تغيير دور صاحب التكت إلى (مشاهدة فقط)، وتم قفل الشات عنه.")
        else:
            await channel.set_permissions(member, view_channel=True, send_messages=True, read_message_history=True)
            self.member_can_talk = True
            await interaction.response.send_message("🔓 تم فتح الشات مجدداً لصاحب التكت ليتمكن من الكتابة.")

    @discord.ui.button(label="قبول ✅", style=discord.ButtonStyle.success, custom_id="accept_apply", row=1)
    async def accept_apply(self, interaction: discord.Interaction, button: discord.ui.Button):
        # التحقق الحصري: هل يملك المستخدم الرتبة المحددة بالظبط أو أدمين عام؟
        has_decision_role = any(role.id == DECISION_ROLE_ID for role in interaction.user.roles)
        if not has_decision_role and not interaction.user.guild_permissions.administrator:
            return await interaction.response.send_message("⚠️ عذراً، هذا الزر مخصص لصاحب رتبة القرار العليا المحددة فقط لقَبول الطلبات!", ephemeral=True)

        guild = interaction.guild
        member = guild.get_member(self.applicant_id)
        role = guild.get_role(ACCEPTED_ROLE_ID)

        if member and role:
            try:
                await member.add_roles(role)
                await member.send(f"🎉 **تهانينا!** لقد تم مراجعة طلبك وقبولك في طاقم الإدارة لـ **{guild.name}**.\nتم منحك رتبة: **𝕄𝕀◠Mystery teams** بنجاح.")
            except Exception as e:
                print(f"خطأ أثناء منح الرتبة: {e}")
        else:
            return await interaction.response.send_message("❌ خطأ: تعذر العثور على العضو أو الرتبة المطلوبة في السيرفر.", ephemeral=True)

        self.accept_apply.disabled = True
        self.accept_apply.label = "تم القبول ✅"
        self.reject_apply.disabled = True

        embed = interaction.message.embeds[0]
        embed.color = discord.Color.green()
        embed.set_footer(text=f"مقبول بواسطة: {interaction.user.name}")
        await interaction.response.edit_message(embed=embed, view=self)

    @discord.ui.button(label="رفض ❌", style=discord.ButtonStyle.danger, custom_id="reject_apply", row=1)
    async def reject_apply(self, interaction: discord.Interaction, button: discord.ui.Button):
        # التحقق الحصري: هل يملك المستخدم الرتبة المحددة بالظبط أو أدمين عام؟
        has_decision_role = any(role.id == DECISION_ROLE_ID for role in interaction.user.roles)
        if not has_decision_role and not interaction.user.guild_permissions.administrator:
            return await interaction.response.send_message("⚠️ عذراً، هذا الزر مخصص لصاحب رتبة القرار العليا المحددة فقط لرفض الطلبات!", ephemeral=True)

        guild = interaction.guild
        member = guild.get_member(self.applicant_id)

        if member:
            try:
                await member.send(f"😔 **نعتذر منك،** لقد تم رفض طلب انضمامك للإدارة في سيرفر **{guild.name}**.\nنتمنى لك التوفيق في فرص قادمة.")
            except:
                pass

        self.reject_apply.disabled = True
        self.reject_apply.label = "تم الرفض ❌"
        self.accept_apply.disabled = True

        embed = interaction.message.embeds[0]
        embed.color = discord.Color.red()
        embed.set_footer(text=f"مرفوض بواسطة: {interaction.user.name}")
        await interaction.response.edit_message(embed=embed, view=self)

    @discord.ui.button(label="مسح الروم 🗑️", style=discord.ButtonStyle.secondary, custom_id="delete_ticket", row=2)
    async def delete_channel(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not self.has_permission(interaction.user, interaction.guild):
            return await interaction.response.send_message("⚠️ عذراً، مسح الروم متاح للمسؤولين المعتمدين لهذه الروم فقط!", ephemeral=True)

        await interaction.response.send_message("🗑️ سيتم حذف هذه الروم خلال 3 ثوانٍ...")
        await discord.utils.sleep_until(discord.utils.utcnow() + datetime.timedelta(seconds=3))
        await interaction.channel.delete()

# --- قائمة السهم المنسدلة للتذاكر العادية ---
class TicketDropdown(discord.ui.Select):
    def __init__(self):
        options = [
            discord.SelectOption(label="الدعم الفني 🛠️", description="فتح تكت دعم فني للمشاكل والاستفسارات وسؤالك عن السبب.", value="support"),
            discord.SelectOption(label="نشر إعلان 📢", description="فتح تكت لمعرفة أسعار الإعلانات وطلب نشر إعلان جديد.", value="ad")
        ]
        super().__init__(placeholder="اضغط هنا وافرز الخيار المناسب لك... 👇", min_values=1, max_values=1, options=options, custom_id="ticket_dropdown")

    async def callback(self, interaction: discord.Interaction):
        guild = interaction.guild
        member = interaction.user
        category = guild.get_channel(CATEGORY_ID)
        random_code = random.randint(1000, 9999)

        if self.values[0] == "support":
            await interaction.response.send_modal(TechSupportModal())

        elif self.values[0] == "ad":
            await interaction.response.defer(ephemeral=True)
            overwrites = {
                guild.default_role: discord.PermissionOverwrite(view_channel=False),
                member: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True)
            }
            for role_id in SUPPORT_ROLES:
                role = guild.get_role(role_id)
                if role:
                    overwrites[role] = discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True)

            channel = await guild.create_text_channel(name=f"ad-{random_code}", category=category, overwrites=overwrites)
            
            ad_text = (
                "📊 **أسعار الإعلانات المتوفرة لدينا:**\n\n"
                "🔹 **إعلان عادي (24 ساعة)** — `1M Credit`\n"
                "🔸 **إعلان مميز (48 ساعة)** — `3M Credit`\n"
                "🚨 **إعلان مع منشن @everyone** — `5M Credit`\n"
                "📌 **إعلان مثبت لمدة 3 أيام** — `7M Credit`\n"
                "💎 **إعلان مثبت لمدة أسبوع** — `12M Credit`\n"
                "🤝 **شراكة سيرفر** — `15M Credit`\n\n"
                "🎁 *ملاحظة: يوجد قيف أواي مجاني مع بعض الباقات حسب العرض الحالي.*"
            )
            embed = discord.Embed(title="📢 طلب نشر إعلان جديد", description=ad_text, color=discord.Color.purple())
            view = TicketControlView(applicant_id=member.id, ticket_type="ad")
            await channel.send(content=f"مرحباً بك {member.mention} في تكت الإعلانات الخاصة بك.", embed=embed, view=view)
            await interaction.followup.send(f"✅ تم إنشاء تكت الإعلانات الخاص بك: {channel.mention}", ephemeral=True)

class TicketDropdownView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(TicketDropdown())

# --- نظام تقديم الإدارة المنفصل ---
class ApplyModal(discord.ui.Modal, title="استمارة التقديم للإدارة"):
    name_age = discord.ui.TextInput(label="الاسم والعمر", placeholder="مثال: خالد / 19 سنة", style=discord.TextStyle.short, required=True)
    reason = discord.ui.TextInput(label="سبب الرغبة في الانضمام للإدارة", style=discord.TextStyle.long, required=True)
    experience = discord.ui.TextInput(label="هل كنت إداري سابقاً؟ اذكر خبرتك", style=discord.TextStyle.long, required=True)
    discord_time = discord.ui.TextInput(label="كم لك في ديسكورد؟ وكم متواجد حالياً؟", placeholder="مثال: سنتين / متواجد 5 ساعات يومياً", style=discord.TextStyle.long, required=True)

    async def on_submit(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="📥 تم استلام بياناتك بنجاح",
            description="شكراً لك على تعبئة الاستمارة الإدارية. تم إرسال طلبك لطاقم الإدارة العليا للمراجعة الحالية والبت بالقرار السريع.",
            color=discord.Color.blue()
        )
        embed.add_field(name="📝 الاسم والعمر:", value=self.name_age.value, inline=False)
        embed.add_field(name="❓ سبب التقديم:", value=self.reason.value, inline=False)
        embed.add_field(name="💼 الخبرة السابقة:", value=self.experience.value, inline=False)
        embed.add_field(name="⏰ التواجد والمدة:", value=self.discord_time.value, inline=False)

        view = TicketControlView(applicant_id=interaction.user.id, ticket_type="apply")
        await interaction.response.edit_message(content=f"**طلب تقديم العضو الإداري:** {interaction.user.mention}", embed=embed, view=view)

class ApplySetupView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="تقديم على الإدارة 📝", style=discord.ButtonStyle.success, custom_id="create_apply_room")
    async def create_room(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        guild = interaction.guild
        member = interaction.user
        category = guild.get_channel(CATEGORY_ID)
        random_code = random.randint(1000, 9999)

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            member: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True)
        }
        
        # حظر بقية رتب الدعم صراحةً لضمان عدم رؤيتها للقناة
        for role_id in SUPPORT_ROLES:
            role = guild.get_role(role_id)
            if role:
                overwrites[role] = discord.PermissionOverwrite(view_channel=False)

        # السماح فقط للرتبتين المطلوبة بالإدارة لرؤية تكت التقديم ومتابعة الاستمارة
        for role_id in ADMIN_ROLES:
            role = guild.get_role(role_id)
            if role:
                overwrites[role] = discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True)

        channel = await guild.create_text_channel(name=f"apply-{random_code}", category=category, overwrites=overwrites)
        
        start_view = discord.ui.View()
        start_btn = discord.ui.Button(label="اضغط هنا لتعبئة الاستمارة 📋", style=discord.ButtonStyle.primary)
        
        async def start_callback(inter: discord.Interaction):
            if inter.user.id != member.id:
                return await inter.response.send_message("هذا الزر مخصص لصاحب التكت فقط!", ephemeral=True)
            await inter.response.send_modal(ApplyModal())
            
        start_btn.callback = start_callback
        start_view.add_item(start_btn)

        await channel.send(
            content=f"مرحباً بك {member.mention} في روم تقديم الإدارة الخاصة بك.\nيرجى الضغط على الزر أدناه لفتح الاستمارة وكتابة معلوماتك الخاصة.",
            view=start_view
        )
        await interaction.followup.send(f"✅ تم إنشاء روم التقديم الخاصة بك: {channel.mention}", ephemeral=True)

# --- أوامر إرسال اللوحات للسيرفر ---

@bot.command(name="setup-tickets")
@commands.has_permissions(administrator=True)
async def setup_tickets(ctx):
    embed = discord.Embed(
        title="🎫 مركز الدعم الفني والإعلانات السريع",
        description="مرحباً بك في مركز الخدمات الخاص بنا! يرجى النقر على السهم المنسدل واختيار القسم المناسب لك ليتم خدمتك فوراً.",
        color=discord.Color.blue()
    )
    await ctx.send(embed=embed, view=TicketDropdownView())

@bot.command(name="setup-apply")
@commands.has_permissions(administrator=True)
async def setup_apply(ctx):
    embed = discord.Embed(
        title="💼 طلب الانضمام لطاقم الإدارة",
        description="إذا كنت ترى في نفسك الكفاءة وتود الانضمام إلينا كإداري، اضغط على الزر أدناه لفتح تكت خاص والبدء بكتابة بياناتك الشخصية.",
        color=discord.Color.dark_gray()
    )
    await ctx.send(embed=embed, view=ApplySetupView())


# تشغيل البوت باستخدام التوكن المخصص له
bot.run('MTUxMzU1MjkwOTE5Mzg0Mjg1MQ.G8n02c.qSjDYEQcEsuP2nqmwALRkv3h01KZYkSU8I4qVk')