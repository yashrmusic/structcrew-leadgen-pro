import React, { useState, useEffect } from 'react';
import {
  Box,
  Typography,
  Paper,
  TextField,
  Button,
  Divider,
  Alert,
  Tabs,
  Tab,
  Switch,
  FormControlLabel,
  Select,
  MenuItem,
  InputLabel,
  FormControl,
} from '@mui/material';
import { Save as SaveIcon } from '@mui/icons-material';

interface TabPanelProps {
  children?: React.ReactNode;
  index: number;
  value: number;
}

function TabPanel(props: TabPanelProps) {
  const { children, value, index, ...other } = props;
  return (
    <div hidden={value !== index} {...other}>
      {value === index && <Box sx={{ p: 3 }}>{children}</Box>}
    </div>
  );
}

const Settings: React.FC = () => {
  const [tabValue, setTabValue] = useState(0);
  const [saved, setSaved] = useState(false);
  
  // Email Settings
  const [emailSettings, setEmailSettings] = useState({
    sender_name: '',
    sender_email: '',
    reply_to: '',
    smtp_host: '',
    smtp_port: 587,
    smtp_user: '',
    smtp_password: '',
    use_tls: true,
  });

  // API Keys
  const [apiKeys, setApiKeys] = useState({
    groq_api_key: '',
    resend_api_key: '',
    brevo_api_key: '',
    openai_api_key: '',
  });

  // Scraping Settings
  const [scrapingSettings, setScrapingSettings] = useState({
    delay_between_requests: 2,
    max_retries: 3,
    use_proxy: false,
    proxy_url: '',
    headless: true,
  });

  // Email Template
  const [emailTemplate, setEmailTemplate] = useState({
    subject: '',
    body: '',
  });

  useEffect(() => {
    // Load settings from localStorage or API
    const savedSettings = localStorage.getItem('settings');
    if (savedSettings) {
      const parsed = JSON.parse(savedSettings);
      setEmailSettings(parsed.emailSettings || emailSettings);
      setApiKeys(parsed.apiKeys || apiKeys);
      setScrapingSettings(parsed.scrapingSettings || scrapingSettings);
      setEmailTemplate(parsed.emailTemplate || emailTemplate);
    }
  }, []);

  const handleSave = () => {
    const settings = {
      emailSettings,
      apiKeys,
      scrapingSettings,
      emailTemplate,
    };
    localStorage.setItem('settings', JSON.stringify(settings));
    setSaved(true);
    setTimeout(() => setSaved(false), 3000);
  };

  return (
    <Box>
      <Typography variant="h4" gutterBottom>
        Settings
      </Typography>

      {saved && (
        <Alert severity="success" sx={{ mb: 3 }}>
          Settings saved successfully!
        </Alert>
      )}

      <Paper>
        <Tabs value={tabValue} onChange={(e, v) => setTabValue(v)}>
          <Tab label="API Keys" />
          <Tab label="Email Configuration" />
          <Tab label="Scraping Settings" />
          <Tab label="Email Template" />
        </Tabs>

        {/* API Keys */}
        <TabPanel value={tabValue} index={0}>
          <Typography variant="h6" gutterBottom>
            API Keys
          </Typography>
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, maxWidth: 600 }}>
            <TextField
              label="Groq API Key (for OCR)"
              type="password"
              value={apiKeys.groq_api_key}
              onChange={(e) => setApiKeys({ ...apiKeys, groq_api_key: e.target.value })}
              helperText="Required for OCR processing"
              fullWidth
            />
            <TextField
              label="Resend API Key"
              type="password"
              value={apiKeys.resend_api_key}
              onChange={(e) => setApiKeys({ ...apiKeys, resend_api_key: e.target.value })}
              helperText="For sending emails via Resend"
              fullWidth
            />
            <TextField
              label="Brevo API Key"
              type="password"
              value={apiKeys.brevo_api_key}
              onChange={(e) => setApiKeys({ ...apiKeys, brevo_api_key: e.target.value })}
              helperText="Alternative email provider"
              fullWidth
            />
            <TextField
              label="OpenAI API Key (Optional)"
              type="password"
              value={apiKeys.openai_api_key}
              onChange={(e) => setApiKeys({ ...apiKeys, openai_api_key: e.target.value })}
              helperText="For advanced OCR (optional)"
              fullWidth
            />
          </Box>
        </TabPanel>

        {/* Email Configuration */}
        <TabPanel value={tabValue} index={1}>
          <Typography variant="h6" gutterBottom>
            Email Configuration
          </Typography>
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, maxWidth: 600 }}>
            <TextField
              label="Sender Name"
              value={emailSettings.sender_name}
              onChange={(e) => setEmailSettings({ ...emailSettings, sender_name: e.target.value })}
              fullWidth
            />
            <TextField
              label="Sender Email"
              value={emailSettings.sender_email}
              onChange={(e) => setEmailSettings({ ...emailSettings, sender_email: e.target.value })}
              fullWidth
            />
            <TextField
              label="Reply-To Email"
              value={emailSettings.reply_to}
              onChange={(e) => setEmailSettings({ ...emailSettings, reply_to: e.target.value })}
              fullWidth
            />
            <Divider sx={{ my: 2 }} />
            <Typography variant="subtitle1">SMTP Configuration (Optional)</Typography>
            <TextField
              label="SMTP Host"
              value={emailSettings.smtp_host}
              onChange={(e) => setEmailSettings({ ...emailSettings, smtp_host: e.target.value })}
              placeholder="smtp.gmail.com"
              fullWidth
            />
            <TextField
              label="SMTP Port"
              type="number"
              value={emailSettings.smtp_port}
              onChange={(e) => setEmailSettings({ ...emailSettings, smtp_port: parseInt(e.target.value) })}
              fullWidth
            />
            <TextField
              label="SMTP Username"
              value={emailSettings.smtp_user}
              onChange={(e) => setEmailSettings({ ...emailSettings, smtp_user: e.target.value })}
              fullWidth
            />
            <TextField
              label="SMTP Password"
              type="password"
              value={emailSettings.smtp_password}
              onChange={(e) => setEmailSettings({ ...emailSettings, smtp_password: e.target.value })}
              fullWidth
            />
            <FormControlLabel
              control={
                <Switch
                  checked={emailSettings.use_tls}
                  onChange={(e) => setEmailSettings({ ...emailSettings, use_tls: e.target.checked })}
                />
              }
              label="Use TLS"
            />
          </Box>
        </TabPanel>

        {/* Scraping Settings */}
        <TabPanel value={tabValue} index={2}>
          <Typography variant="h6" gutterBottom>
            Scraping Settings
          </Typography>
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, maxWidth: 600 }}>
            <TextField
              label="Delay Between Requests (seconds)"
              type="number"
              value={scrapingSettings.delay_between_requests}
              onChange={(e) => setScrapingSettings({ ...scrapingSettings, delay_between_requests: parseInt(e.target.value) })}
              helperText="Higher values reduce chance of being blocked"
              fullWidth
            />
            <TextField
              label="Max Retries"
              type="number"
              value={scrapingSettings.max_retries}
              onChange={(e) => setScrapingSettings({ ...scrapingSettings, max_retries: parseInt(e.target.value) })}
              fullWidth
            />
            <FormControlLabel
              control={
                <Switch
                  checked={scrapingSettings.use_proxy}
                  onChange={(e) => setScrapingSettings({ ...scrapingSettings, use_proxy: e.target.checked })}
                />
              }
              label="Use Proxy"
            />
            {scrapingSettings.use_proxy && (
              <TextField
                label="Proxy URL"
                value={scrapingSettings.proxy_url}
                onChange={(e) => setScrapingSettings({ ...scrapingSettings, proxy_url: e.target.value })}
                placeholder="http://user:pass@proxy:port"
                fullWidth
              />
            )}
            <FormControlLabel
              control={
                <Switch
                  checked={scrapingSettings.headless}
                  onChange={(e) => setScrapingSettings({ ...scrapingSettings, headless: e.target.checked })}
                />
              }
              label="Run Browser in Headless Mode"
            />
          </Box>
        </TabPanel>

        {/* Email Template */}
        <TabPanel value={tabValue} index={3}>
          <Typography variant="h6" gutterBottom>
            Default Email Template
          </Typography>
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, maxWidth: 800 }}>
            <TextField
              label="Subject"
              value={emailTemplate.subject}
              onChange={(e) => setEmailTemplate({ ...emailTemplate, subject: e.target.value })}
              placeholder="Job Opportunity - {{job_title}}"
              fullWidth
            />
            <TextField
              label="Email Body"
              value={emailTemplate.body}
              onChange={(e) => setEmailTemplate({ ...emailTemplate, body: e.target.value })}
              placeholder="Dear {{company_name}},

I noticed you're looking for {{job_title}}...

Best regards,
{{sender_name}}"
              multiline
              rows={10}
              fullWidth
            />
            <Typography variant="caption" color="text.secondary">
              Available variables: {'{{company_name}}'}, {'{{job_title}}'}, {'{{sender_name}}'}
            </Typography>
          </Box>
        </TabPanel>

        <Box sx={{ p: 3, pt: 0 }}>
          <Button
            variant="contained"
            startIcon={<SaveIcon />}
            onClick={handleSave}
            size="large"
          >
            Save Settings
          </Button>
        </Box>
      </Paper>
    </Box>
  );
};

export default Settings;
