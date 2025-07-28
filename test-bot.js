require('dotenv').config();
  const { Telegraf } = require('telegraf');

  const bot = new Telegraf(process.env.BOT_TOKEN);

bot.start((ctx) => ctx.reply('Hello! The bot is working correctly!'));
bot.help((ctx) => ctx.reply('Send me a message and I will echo it back!'));
bot.on('message', (ctx) => ctx.reply(`You said: ${ctx.message.text}`));

bot.launch();
console.log('Test bot started!');
