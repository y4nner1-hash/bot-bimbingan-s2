# Telegram Bot - Bimbingan Mahasiswa S2
# Kaprodi Magister Manajemen UNIKU

import os
import json
import logging
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ConversationHandler,
    ContextTypes,
    filters
)

# Configuration - Load from BOT_CONFIG.env
def load_config():
    """Load configuration from BOT_CONFIG.env file"""
    config = {
        "BOT_TOKEN": None,
        "DOSEN_ID": 0,
        "DEBUG": False
    }
    
    config_file = "BOT_CONFIG.env"
    if os.path.exists(config_file):
        with open(config_file, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    key = key.strip()
                    value = value.strip()
                    
                    if key in config:
                        if key == "DOSEN_ID":
                            config[key] = int(value) if value.isdigit() else 0
                        elif key == "DEBUG":
                            config[key] = value.lower() == "true"
                        else:
                            config[key] = value
    
    return config

config = load_config()
BOT_TOKEN = config["BOT_TOKEN"]
DOSEN_ID = config["DOSEN_ID"]
DATA_FILE = "bimbingan_data.json"

# Conversation states
TAMBAH_NAMA, TAMBAH_NIM, TAMBAH_TESIS, TAMBAH_TAHAP = range(4)
BIMBINGAN_PILIH, BIMBINGAN_CATATAN = range(4, 6)
SUBMIT_UPDATE = 6

# Setup logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# ==================== DATA MANAGEMENT ====================

def load_data():
    """Load data from JSON file"""
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {"students": {}, "meetings": []}

def save_data(data):
    """Save data to JSON file"""
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def is_dosen(user_id):
    """Check if user is dosen"""
    return user_id == DOSEN_ID

def get_student_by_nim(nim):
    """Get student data by NIM"""
    data = load_data()
    return data["students"].get(nim)

def get_student_by_user_id(user_id):
    """Get student data by Telegram user ID"""
    data = load_data()
    for nim, student in data["students"].items():
        if student.get("telegram_id") == user_id:
            return student
    return None

def get_stage_label(stage):
    """Get Indonesian label for stage"""
    labels = {
        "proposal": "Proposal",
        "riset": "Riset & Pengumpulan Data",
        "penulisan": "Penulisan Tesis",
        "revisi": "Revisi",
        "sidang": "Persiapan Sidang"
    }
    return labels.get(stage, stage)

def get_progress_percentage(stage):
    """Get progress percentage for stage"""
    stages = {
        "proposal": 20,
        "riset": 40,
        "penulisan": 60,
        "revisi": 80,
        "sidang": 95
    }
    return stages.get(stage, 0)

# ==================== COMMAND HANDLERS ====================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start command"""
    user = update.effective_user
    
    if is_dosen(user.id):
        message = (
            f"👋 Selamat datang, Kaprodi!\n\n"
            f"📋 **Commands Dosen:**\n"
            f"/tambah - Tambah mahasiswa baru\n"
            f"/bimbingan - Catat bimbingan\n"
            f"/list - Lihat semua mahasiswa\n"
            f"/evaluasi - Status progress mahasiswa\n"
            f"/laporan - Download laporan lengkap\n\n"
            f"/help - Lihat bantuan lengkap"
        )
    else:
        message = (
            f"👋 Halo {user.first_name}!\n\n"
            f"📚 **Commands Mahasiswa:**\n"
            f"/status - Cek progress kamu\n"
            f"/history - Riwayat bimbingan\n"
            f"/submit - Submit progress update\n\n"
            f"/help - Lihat bantuan lengkap"
        )
    
    await update.message.reply_text(message, parse_mode='Markdown')

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /help command"""
    user = update.effective_user
    
    if is_dosen(user.id):
        message = (
            "📖 **Bantuan - Dosen**\n\n"
            "**Menambah Mahasiswa:**\n"
            "1. Ketik /tambah\n"
            "2. Ikuti instruksi bot\n"
            "3. Mahasiswa akan dapat notifikasi untuk connect\n\n"
            "**Mencatat Bimbingan:**\n"
            "1. Ketik /bimbingan\n"
            "2. Pilih mahasiswa\n"
            "3. Tulis catatan bimbingan\n"
            "4. Mahasiswa otomatis dapat notifikasi\n\n"
            "**Tips:**\n"
            "- Gunakan /list untuk cek semua mahasiswa\n"
            "- Gunakan /evaluasi untuk monitor progress\n"
            "- Data otomatis tersimpan & aman"
        )
    else:
        message = (
            "📖 **Bantuan - Mahasiswa**\n\n"
            "**Cek Status:**\n"
            "Ketik /status untuk lihat:\n"
            "- Progress tesis kamu\n"
            "- Tahap saat ini\n"
            "- Jumlah bimbingan\n\n"
            "**Lihat History:**\n"
            "Ketik /history untuk lihat semua catatan bimbingan\n\n"
            "**Submit Update:**\n"
            "Ketik /submit untuk kirim progress update ke dosen\n\n"
            "**Butuh Bantuan?**\n"
            "Hubungi dosen pembimbing kamu"
        )
    
    await update.message.reply_text(message, parse_mode='Markdown')

# ==================== DOSEN: TAMBAH MAHASISWA ====================

async def tambah_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start conversation to add new student"""
    if not is_dosen(update.effective_user.id):
        await update.message.reply_text("⛔ Command ini hanya untuk dosen.")
        return ConversationHandler.END
    
    await update.message.reply_text(
        "➕ **Tambah Mahasiswa Baru**\n\n"
        "Silakan ketik **nama lengkap mahasiswa**:",
        parse_mode='Markdown'
    )
    return TAMBAH_NAMA

async def tambah_nama(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle student name input"""
    context.user_data['new_student_name'] = update.message.text.strip()
    
    await update.message.reply_text(
        f"✅ Nama: {context.user_data['new_student_name']}\n\n"
        f"Silakan ketik **NIM mahasiswa**:",
        parse_mode='Markdown'
    )
    return TAMBAH_NIM

async def tambah_nim(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle student NIM input"""
    nim = update.message.text.strip()
    
    # Check if NIM already exists
    if get_student_by_nim(nim):
        await update.message.reply_text(
            f"⚠️ NIM {nim} sudah terdaftar!\n\n"
            f"Ketik /tambah untuk mulai lagi."
        )
        return ConversationHandler.END
    
    context.user_data['new_student_nim'] = nim
    
    await update.message.reply_text(
        f"✅ NIM: {nim}\n\n"
        f"Silakan ketik **judul tesis** (draft):",
        parse_mode='Markdown'
    )
    return TAMBAH_TESIS

async def tambah_tesis(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle thesis title input"""
    context.user_data['new_student_thesis'] = update.message.text.strip()
    
    keyboard = [
        [InlineKeyboardButton("Proposal", callback_data="stage_proposal")],
        [InlineKeyboardButton("Riset & Pengumpulan Data", callback_data="stage_riset")],
        [InlineKeyboardButton("Penulisan Tesis", callback_data="stage_penulisan")],
        [InlineKeyboardButton("Revisi", callback_data="stage_revisi")],
        [InlineKeyboardButton("Persiapan Sidang", callback_data="stage_sidang")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        f"✅ Judul Tesis: {context.user_data['new_student_thesis'][:50]}...\n\n"
        f"Pilih **tahap saat ini**:",
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )
    return TAMBAH_TAHAP

async def tambah_tahap(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle stage selection and save student"""
    query = update.callback_query
    await query.answer()
    
    stage = query.data.replace("stage_", "")
    
    # Save student data
    data = load_data()
    nim = context.user_data['new_student_nim']
    
    student = {
        "name": context.user_data['new_student_name'],
        "nim": nim,
        "thesis": context.user_data['new_student_thesis'],
        "stage": stage,
        "progress": get_progress_percentage(stage),
        "telegram_id": None,  # Will be set when student connects
        "created_at": datetime.now().isoformat()
    }
    
    data["students"][nim] = student
    save_data(data)
    
    await query.edit_message_text(
        f"✅ **Mahasiswa berhasil ditambahkan!**\n\n"
        f"📝 Nama: {student['name']}\n"
        f"🎓 NIM: {student['nim']}\n"
        f"📚 Tahap: {get_stage_label(stage)}\n"
        f"📊 Progress: {student['progress']}%\n\n"
        f"Mahasiswa dapat connect dengan ketik:\n"
        f"`/connect {nim}`\n\n"
        f"_(Share command ini ke mahasiswa)_",
        parse_mode='Markdown'
    )
    
    # Clear conversation data
    context.user_data.clear()
    return ConversationHandler.END

async def tambah_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Cancel add student conversation"""
    await update.message.reply_text("❌ Pembuat mahasiswa dibatalkan.")
    context.user_data.clear()
    return ConversationHandler.END

# ==================== CONNECT MAHASISWA ====================

async def connect(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /connect NIM command for students"""
    if is_dosen(update.effective_user.id):
        await update.message.reply_text("⛔ Command ini untuk mahasiswa.")
        return
    
    if not context.args:
        await update.message.reply_text(
            "⚠️ Format: `/connect NIM`\n\n"
            "Contoh: `/connect 2024001`",
            parse_mode='Markdown'
        )
        return
    
    nim = context.args[0].strip()
    student = get_student_by_nim(nim)
    
    if not student:
        await update.message.reply_text(f"❌ NIM {nim} tidak ditemukan.")
        return
    
    if student.get("telegram_id"):
        await update.message.reply_text(f"⚠️ NIM {nim} sudah terconnect.")
        return
    
    # Update student with Telegram ID
    data = load_data()
    data["students"][nim]["telegram_id"] = update.effective_user.id
    save_data(data)
    
    await update.message.reply_text(
        f"✅ **Berhasil Connect!**\n\n"
        f"📝 Nama: {student['name']}\n"
        f"🎓 NIM: {nim}\n"
        f"📚 Tahap: {get_stage_label(student['stage'])}\n\n"
        f"Ketik /help untuk melihat commands."
    )

# ==================== DOSEN: LIST MAHASISWA ====================

async def list_students(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """List all students"""
    if not is_dosen(update.effective_user.id):
        await update.message.reply_text("⛔ Command ini hanya untuk dosen.")
        return
    
    data = load_data()
    students = data["students"]
    
    if not students:
        await update.message.reply_text("📋 Belum ada mahasiswa bimbingan.")
        return
    
    message = "📋 **Daftar Mahasiswa Bimbingan**\n\n"
    
    for nim, student in students.items():
        meetings_count = len([m for m in data["meetings"] if m["nim"] == nim])
        status = "🟢" if student.get("telegram_id") else "🔴"
        
        message += (
            f"{status} **{student['name']}**\n"
            f"   NIM: `{nim}`\n"
            f"   Tahap: {get_stage_label(student['stage'])} ({student['progress']}%)\n"
            f"   Bimbingan: {meetings_count}x\n\n"
        )
    
    message += "\n🟢 Connected | 🔴 Belum connect"
    
    await update.message.reply_text(message, parse_mode='Markdown')

# ==================== DOSEN: BIMBINGAN ====================

async def bimbingan_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start conversation to record meeting"""
    if not is_dosen(update.effective_user.id):
        await update.message.reply_text("⛔ Command ini hanya untuk dosen.")
        return ConversationHandler.END
    
    data = load_data()
    students = data["students"]
    
    if not students:
        await update.message.reply_text("⚠️ Belum ada mahasiswa. Gunakan /tambah terlebih dahulu.")
        return ConversationHandler.END
    
    # Create keyboard with student list
    keyboard = []
    for nim, student in students.items():
        keyboard.append([InlineKeyboardButton(
            f"{student['name']} ({nim})",
            callback_data=f"meet_{nim}"
        )])
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        "📝 **Catat Bimbingan**\n\nPilih mahasiswa:",
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )
    return BIMBINGAN_PILIH

async def bimbingan_pilih(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle student selection for meeting"""
    query = update.callback_query
    await query.answer()
    
    nim = query.data.replace("meet_", "")
    student = get_student_by_nim(nim)
    
    if not student:
        await query.edit_message_text("❌ Mahasiswa tidak ditemukan.")
        return ConversationHandler.END
    
    context.user_data['meeting_nim'] = nim
    context.user_data['meeting_student_name'] = student['name']
    
    await query.edit_message_text(
        f"✅ Mahasiswa: {student['name']}\n\n"
        f"Silakan ketik **catatan bimbingan**:\n"
        f"_(Diskusi, feedback, action items, dll)_",
        parse_mode='Markdown'
    )
    return BIMBINGAN_CATATAN

async def bimbingan_catatan(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle meeting notes input"""
    notes = update.message.text.strip()
    nim = context.user_data['meeting_nim']
    student_name = context.user_data['meeting_student_name']
    
    # Save meeting
    data = load_data()
    meeting = {
        "id": int(datetime.now().timestamp()),
        "nim": nim,
        "date": datetime.now().isoformat(),
        "notes": notes,
        "created_by": update.effective_user.id
    }
    
    data["meetings"].append(meeting)
    save_data(data)
    
    # Notify student if connected
    student = data["students"][nim]
    if student.get("telegram_id"):
        try:
            await context.bot.send_message(
                chat_id=student["telegram_id"],
                text=(
                    f"📝 **Bimbingan Baru**\n\n"
                    f"Tanggal: {datetime.now().strftime('%d %B %Y')}\n\n"
                    f"**Catatan:**\n{notes}\n\n"
                    f"Lihat history: /history"
                ),
                parse_mode='Markdown'
            )
        except Exception as e:
            logger.error(f"Failed to notify student: {e}")
    
    await update.message.reply_text(
        f"✅ **Bimbingan berhasil dicatat!**\n\n"
        f"👤 Mahasiswa: {student_name}\n"
        f"📅 Tanggal: {datetime.now().strftime('%d %B %Y')}\n"
        f"📝 Catatan: {notes[:100]}...\n\n"
        f"{'✉️ Notifikasi terkirim ke mahasiswa' if student.get('telegram_id') else '⚠️ Mahasiswa belum connect'}"
    )
    
    context.user_data.clear()
    return ConversationHandler.END

async def bimbingan_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Cancel bimbingan conversation"""
    await update.message.reply_text("❌ Pencatatan bimbingan dibatalkan.")
    context.user_data.clear()
    return ConversationHandler.END

# ==================== DOSEN: EVALUASI ====================

async def evaluasi(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show evaluation of all students"""
    if not is_dosen(update.effective_user.id):
        await update.message.reply_text("⛔ Command ini hanya untuk dosen.")
        return
    
    data = load_data()
    students = data["students"]
    
    if not students:
        await update.message.reply_text("📋 Belum ada mahasiswa bimbingan.")
        return
    
    message = "📊 **Evaluasi Progress Mahasiswa**\n\n"
    
    for nim, student in students.items():
        meetings = [m for m in data["meetings"] if m["nim"] == nim]
        meetings_count = len(meetings)
        
        # Determine status
        if student['stage'] == 'sidang':
            status = "🎯 Siap Sidang"
        elif meetings_count >= 4:
            status = "✅ Aktif"
        elif meetings_count == 0:
            status = "⚠️ Belum Bimbingan"
        else:
            status = "⏳ Perlu Bimbingan"
        
        last_meeting = meetings[-1]['date'] if meetings else None
        last_meeting_str = datetime.fromisoformat(last_meeting).strftime('%d %b %Y') if last_meeting else 'Belum ada'
        
        message += (
            f"**{student['name']}**\n"
            f"   Status: {status}\n"
            f"   Tahap: {get_stage_label(student['stage'])} ({student['progress']}%)\n"
            f"   Bimbingan: {meetings_count}x\n"
            f"   Terakhir: {last_meeting_str}\n\n"
        )
    
    await update.message.reply_text(message, parse_mode='Markdown')

# ==================== DOSEN: LAPORAN ====================

async def laporan(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Generate full report"""
    if not is_dosen(update.effective_user.id):
        await update.message.reply_text("⛔ Command ini hanya untuk dosen.")
        return
    
    data = load_data()
    students = data["students"]
    meetings = data["meetings"]
    
    if not students:
        await update.message.reply_text("📋 Belum ada data.")
        return
    
    # Generate report text
    report = "📊 **LAPORAN BIMBINGAN MAHASISWA S2**\n"
    report += f"Kaprodi Magister Manajemen UNIKU\n\n"
    report += f"Tanggal: {datetime.now().strftime('%d %B %Y')}\n"
    report += "="*40 + "\n\n"
    
    report += f"📈 **RINGKASAN**\n"
    report += f"Total Mahasiswa: {len(students)}\n"
    report += f"Total Bimbingan: {len(meetings)}\n\n"
    
    report += "="*40 + "\n\n"
    
    for nim, student in students.items():
        student_meetings = [m for m in meetings if m["nim"] == nim]
        
        report += f"👤 **{student['name']}** ({nim})\n"
        report += f"Tesis: {student['thesis']}\n"
        report += f"Tahap: {get_stage_label(student['stage'])} ({student['progress']}%)\n"
        report += f"Total Bimbingan: {len(student_meetings)}x\n\n"
        
        if student_meetings:
            report += "📝 Riwayat Bimbingan:\n"
            for i, meeting in enumerate(student_meetings, 1):
                date_obj = datetime.fromisoformat(meeting['date'])
                report += f"\n{i}. {date_obj.strftime('%d %B %Y')}\n"
                report += f"   {meeting['notes']}\n"
        else:
            report += "⚠️ Belum ada bimbingan\n"
        
        report += "\n" + "="*40 + "\n\n"
    
    # Send as file if too long
    if len(report) > 4000:
        filename = f"laporan_bimbingan_{datetime.now().strftime('%Y%m%d')}.txt"
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(report)
        
        await update.message.reply_document(
            document=open(filename, 'rb'),
            filename=filename,
            caption="📊 Laporan Bimbingan (Full)"
        )
        os.remove(filename)
    else:
        await update.message.reply_text(report, parse_mode='Markdown')

# ==================== MAHASISWA: STATUS ====================

async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show student status"""
    if is_dosen(update.effective_user.id):
        await update.message.reply_text("⛔ Command ini untuk mahasiswa.")
        return
    
    student = get_student_by_user_id(update.effective_user.id)
    
    if not student:
        await update.message.reply_text(
            "⚠️ Kamu belum terdaftar.\n\n"
            "Hubungi dosen pembimbing untuk mendapatkan command `/connect NIM`",
            parse_mode='Markdown'
        )
        return
    
    data = load_data()
    meetings = [m for m in data["meetings"] if m["nim"] == student["nim"]]
    
    progress_bar = "▓" * (student['progress'] // 10) + "░" * (10 - student['progress'] // 10)
    
    message = (
        f"📊 **Status Progress Kamu**\n\n"
        f"👤 Nama: {student['name']}\n"
        f"🎓 NIM: {student['nim']}\n"
        f"📚 Tahap: {get_stage_label(student['stage'])}\n\n"
        f"📈 Progress: {student['progress']}%\n"
        f"{progress_bar}\n\n"
        f"📝 Total Bimbingan: {len(meetings)}x\n"
    )
    
    if meetings:
        last_meeting = meetings[-1]
        date_obj = datetime.fromisoformat(last_meeting['date'])
        message += f"🕐 Terakhir: {date_obj.strftime('%d %B %Y')}\n"
    
    message += "\n💡 Ketik /history untuk lihat riwayat bimbingan"
    
    await update.message.reply_text(message, parse_mode='Markdown')

# ==================== MAHASISWA: HISTORY ====================

async def history(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show meeting history"""
    if is_dosen(update.effective_user.id):
        await update.message.reply_text("⛔ Command ini untuk mahasiswa.")
        return
    
    student = get_student_by_user_id(update.effective_user.id)
    
    if not student:
        await update.message.reply_text("⚠️ Kamu belum terdaftar.")
        return
    
    data = load_data()
    meetings = [m for m in data["meetings"] if m["nim"] == student["nim"]]
    
    if not meetings:
        await update.message.reply_text("📝 Belum ada riwayat bimbingan.")
        return
    
    message = f"📝 **Riwayat Bimbingan**\n\n"
    
    for i, meeting in enumerate(meetings, 1):
        date_obj = datetime.fromisoformat(meeting['date'])
        message += (
            f"**{i}. {date_obj.strftime('%d %B %Y')}**\n"
            f"{meeting['notes']}\n\n"
        )
    
    await update.message.reply_text(message, parse_mode='Markdown')

# ==================== MAHASISWA: SUBMIT UPDATE ====================

async def submit_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start submit update conversation"""
    if is_dosen(update.effective_user.id):
        await update.message.reply_text("⛔ Command ini untuk mahasiswa.")
        return ConversationHandler.END
    
    student = get_student_by_user_id(update.effective_user.id)
    
    if not student:
        await update.message.reply_text("⚠️ Kamu belum terdaftar.")
        return ConversationHandler.END
    
    await update.message.reply_text(
        "📤 **Submit Progress Update**\n\n"
        "Silakan ketik **update progress** kamu:\n"
        "_(Misalnya: sudah selesai BAB 1, lagi mulai BAB 2, dll)_",
        parse_mode='Markdown'
    )
    return SUBMIT_UPDATE

async def submit_update(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle submit update"""
    student = get_student_by_user_id(update.effective_user.id)
    update_text = update.message.text.strip()
    
    # Send to dosen
    try:
        await context.bot.send_message(
            chat_id=DOSEN_ID,
            text=(
                f"📤 **Progress Update dari Mahasiswa**\n\n"
                f"👤 {student['name']} ({student['nim']})\n"
                f"📚 Tahap: {get_stage_label(student['stage'])}\n\n"
                f"**Update:**\n{update_text}"
            ),
            parse_mode='Markdown'
        )
        
        await update.message.reply_text(
            "✅ Update berhasil dikirim ke dosen pembimbing!\n\n"
            "Tunggu feedback dari dosen ya 😊"
        )
    except Exception as e:
        logger.error(f"Failed to send update to dosen: {e}")
        await update.message.reply_text("❌ Gagal mengirim update. Coba lagi nanti.")
    
    return ConversationHandler.END

async def submit_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Cancel submit update"""
    await update.message.reply_text("❌ Submit update dibatalkan.")
    return ConversationHandler.END

# ==================== MAIN ====================

def main():
    """Start the bot"""
    # Create application
    application = Application.builder().token(BOT_TOKEN).build()
    
    # Add handlers
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("list", list_students))
    application.add_handler(CommandHandler("evaluasi", evaluasi))
    application.add_handler(CommandHandler("laporan", laporan))
    application.add_handler(CommandHandler("connect", connect))
    application.add_handler(CommandHandler("status", status))
    application.add_handler(CommandHandler("history", history))
    
    # Conversation: Tambah Mahasiswa
    tambah_conv = ConversationHandler(
        entry_points=[CommandHandler("tambah", tambah_start)],
        states={
            TAMBAH_NAMA: [MessageHandler(filters.TEXT & ~filters.COMMAND, tambah_nama)],
            TAMBAH_NIM: [MessageHandler(filters.TEXT & ~filters.COMMAND, tambah_nim)],
            TAMBAH_TESIS: [MessageHandler(filters.TEXT & ~filters.COMMAND, tambah_tesis)],
            TAMBAH_TAHAP: [CallbackQueryHandler(tambah_tahap, pattern="^stage_")]
        },
        fallbacks=[CommandHandler("cancel", tambah_cancel)]
    )
    application.add_handler(tambah_conv)
    
    # Conversation: Bimbingan
    bimbingan_conv = ConversationHandler(
        entry_points=[CommandHandler("bimbingan", bimbingan_start)],
        states={
            BIMBINGAN_PILIH: [CallbackQueryHandler(bimbingan_pilih, pattern="^meet_")],
            BIMBINGAN_CATATAN: [MessageHandler(filters.TEXT & ~filters.COMMAND, bimbingan_catatan)]
        },
        fallbacks=[CommandHandler("cancel", bimbingan_cancel)]
    )
    application.add_handler(bimbingan_conv)
    
    # Conversation: Submit Update
    submit_conv = ConversationHandler(
        entry_points=[CommandHandler("submit", submit_start)],
        states={
            SUBMIT_UPDATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, submit_update)]
        },
        fallbacks=[CommandHandler("cancel", submit_cancel)]
    )
    application.add_handler(submit_conv)
    
    # Start bot
    logger.info("Bot started!")
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()
