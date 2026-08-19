const express = require('express');
const bodyParser = require('body-parser');
const app = express();
app.use(bodyParser.json());

let settings = {};

function merge(obj, userInput) {
    for (let key in userInput) {
        if (typeof userInput[key] === 'object') {
            if (!obj[key]) obj[key] = {};
            merge(obj[key], userInput[key]);
        } else {
            obj[key] = userInput[key];
        }
    }
}

app.get('/health', (req, res) => res.json({status: 'ok', lab: 'proto-pollution'}));

app.post('/api/settings', (req, res) => {
    // VULNERABLE: deep merge allows prototype pollution
    merge(settings, req.body);
    res.send('Settings updated');
});

app.get('/api/status', (req, res) => {
    let response = { status: 'running' };
    if (({}).isAdmin === true) {
        response.flag = process.env.LAB_FLAG || 'FLAG{NOT_SET}';
    }
    res.json(response);
});

app.listen(8080, () => console.log('Listening on 8080'));
