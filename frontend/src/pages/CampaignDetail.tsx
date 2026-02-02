import React, { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import {
  Box,
  Typography,
  Paper,
  Grid,
  LinearProgress,
  Chip,
  Tabs,
  Tab,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Button,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  TextField,
  List,
  ListItem,
  ListItemText,
} from '@mui/material';
import {
  PlayArrow as PlayIcon,
  Refresh as RefreshIcon,
  Email as EmailIcon,
} from '@mui/icons-material';
import { campaignsApi } from '../services/api';
import { Campaign, Post, Email } from '../types';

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

const CampaignDetail: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const [campaign, setCampaign] = useState<Campaign | null>(null);
  const [posts, setPosts] = useState<Post[]>([]);
  const [emails, setEmails] = useState<Email[]>([]);
  const [tabValue, setTabValue] = useState(0);
  const [loading, setLoading] = useState(true);
  const [emailDialogOpen, setEmailDialogOpen] = useState(false);
  const [selectedEmail, setSelectedEmail] = useState<Email | null>(null);

  useEffect(() => {
    if (id) {
      loadCampaign();
    }
  }, [id]);

  const loadCampaign = async () => {
    try {
      const response = await campaignsApi.getById(Number(id));
      setCampaign(response.data);
      loadPosts();
      loadEmails();
    } catch (error) {
      console.error('Failed to load campaign:', error);
    } finally {
      setLoading(false);
    }
  };

  const loadPosts = async () => {
    try {
      const response = await campaignsApi.getPosts(Number(id));
      setPosts(response.data.posts);
    } catch (error) {
      console.error('Failed to load posts:', error);
    }
  };

  const loadEmails = async () => {
    try {
      const response = await campaignsApi.getEmails(Number(id));
      setEmails(response.data.emails);
    } catch (error) {
      console.error('Failed to load emails:', error);
    }
  };

  const handleStartScraping = async () => {
    try {
      await campaignsApi.start(Number(id));
      loadCampaign();
    } catch (error) {
      console.error('Failed to start scraping:', error);
    }
  };

  const handleRunOCR = async () => {
    try {
      await campaignsApi.runOCR(Number(id));
      loadCampaign();
    } catch (error) {
      console.error('Failed to run OCR:', error);
    }
  };

  const handleSendEmails = async () => {
    try {
      await campaignsApi.sendEmails(Number(id));
      loadCampaign();
    } catch (error) {
      console.error('Failed to send emails:', error);
    }
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'completed': return 'success';
      case 'failed': return 'error';
      case 'scraping':
      case 'ocr':
      case 'sending': return 'warning';
      default: return 'default';
    }
  };

  if (loading) {
    return <LinearProgress />;
  }

  if (!campaign) {
    return <Typography>Campaign not found</Typography>;
  }

  return (
    <Box>
      <Typography variant="h4" gutterBottom>
        {campaign.name}
      </Typography>

      {/* Campaign Overview */}
      <Paper sx={{ p: 3, mb: 3 }}>
        <Grid container spacing={3}>
          <Grid size={{ xs: 12, md: 6 }}>
            <Typography variant="body1">
              <strong>Target:</strong> @{campaign.target_username}
            </Typography>
            <Typography variant="body1">
              <strong>Max Posts:</strong> {campaign.max_posts}
            </Typography>
            <Typography variant="body1">
              <strong>Status:</strong>{' '}
              <Chip
                label={campaign.status}
                color={getStatusColor(campaign.status) as any}
                size="small"
              />
            </Typography>
          </Grid>
          <Grid size={{ xs: 12, md: 6 }}>
            <Typography variant="body1">
              <strong>Posts Scraped:</strong> {campaign.posts_scraped}
            </Typography>
            <Typography variant="body1">
              <strong>Emails Found:</strong> {campaign.emails_found}
            </Typography>
            <Typography variant="body1">
              <strong>Emails Sent:</strong> {campaign.emails_sent}
            </Typography>
          </Grid>
        </Grid>

        <Box sx={{ mt: 3 }}>
          <LinearProgress
            variant="determinate"
            value={campaign.progress}
            sx={{ height: 10, borderRadius: 5 }}
          />
          <Typography variant="body2" sx={{ mt: 1 }}>
            Progress: {campaign.progress}%
          </Typography>
        </Box>

        <Box sx={{ mt: 3, display: 'flex', gap: 2 }}>
          {campaign.status === 'pending' && (
            <Button
              variant="contained"
              startIcon={<PlayIcon />}
              onClick={handleStartScraping}
            >
              Start Scraping
            </Button>
          )}
          {campaign.status === 'scraped' && (
            <Button
              variant="contained"
              startIcon={<RefreshIcon />}
              onClick={handleRunOCR}
            >
              Run OCR
            </Button>
          )}
          {campaign.status === 'ocr_complete' && (
            <Button
              variant="contained"
              startIcon={<EmailIcon />}
              onClick={handleSendEmails}
            >
              Send Emails
            </Button>
          )}
        </Box>
      </Paper>

      {/* Tabs */}
      <Paper>
        <Tabs value={tabValue} onChange={(e, v) => setTabValue(v)}>
          <Tab label={`Posts (${posts.length})`} />
          <Tab label={`Emails (${emails.length})`} />
        </Tabs>

        <TabPanel value={tabValue} index={0}>
          <TableContainer>
            <Table>
              <TableHead>
                <TableRow>
                  <TableCell>Post ID</TableCell>
                  <TableCell>Caption Preview</TableCell>
                  <TableCell>OCR Status</TableCell>
                  <TableCell>Emails Found</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {posts.map((post) => (
                  <TableRow key={post.id}>
                    <TableCell>{post.post_id}</TableCell>
                    <TableCell>
                      {post.caption
                        ? post.caption.substring(0, 100) + '...'
                        : 'No caption'}
                    </TableCell>
                    <TableCell>
                      <Chip
                        label={post.ocr_text ? 'Processed' : 'Pending'}
                        color={post.ocr_text ? 'success' : 'default'}
                        size="small"
                      />
                    </TableCell>
                    <TableCell>{post.emails?.length || 0}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
        </TabPanel>

        <TabPanel value={tabValue} index={1}>
          <TableContainer>
            <Table>
              <TableHead>
                <TableRow>
                  <TableCell>Email</TableCell>
                  <TableCell>Company</TableCell>
                  <TableCell>Status</TableCell>
                  <TableCell>Sent At</TableCell>
                  <TableCell>Actions</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {emails.map((email) => (
                  <TableRow key={email.id}>
                    <TableCell>{email.email}</TableCell>
                    <TableCell>{email.company_name || '-'}</TableCell>
                    <TableCell>
                      <Chip
                        label={email.status}
                        color={
                          email.status === 'sent'
                            ? 'success'
                            : email.status === 'failed'
                            ? 'error'
                            : 'default'
                        }
                        size="small"
                      />
                    </TableCell>
                    <TableCell>
                      {email.sent_at
                        ? new Date(email.sent_at).toLocaleString()
                        : '-'}
                    </TableCell>
                    <TableCell>
                      <Button
                        size="small"
                        onClick={() => {
                          setSelectedEmail(email);
                          setEmailDialogOpen(true);
                        }}
                      >
                        View
                      </Button>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
        </TabPanel>
      </Paper>

      {/* Email Detail Dialog */}
      <Dialog
        open={emailDialogOpen}
        onClose={() => setEmailDialogOpen(false)}
        maxWidth="sm"
        fullWidth
      >
        <DialogTitle>Email Details</DialogTitle>
        <DialogContent>
          {selectedEmail && (
            <List>
              <ListItem>
                <ListItemText
                  primary="Email"
                  secondary={selectedEmail.email}
                />
              </ListItem>
              <ListItem>
                <ListItemText
                  primary="Company"
                  secondary={selectedEmail.company_name || 'N/A'}
                />
              </ListItem>
              <ListItem>
                <ListItemText
                  primary="Job Title"
                  secondary={selectedEmail.job_title || 'N/A'}
                />
              </ListItem>
              <ListItem>
                <ListItemText
                  primary="Status"
                  secondary={selectedEmail.status}
                />
              </ListItem>
              <ListItem>
                <ListItemText
                  primary="Opened"
                  secondary={selectedEmail.opened ? 'Yes' : 'No'}
                />
              </ListItem>
              <ListItem>
                <ListItemText
                  primary="Replied"
                  secondary={selectedEmail.replied ? 'Yes' : 'No'}
                />
              </ListItem>
              {selectedEmail.error_message && (
                <ListItem>
                  <ListItemText
                    primary="Error"
                    secondary={selectedEmail.error_message}
                    secondaryTypographyProps={{ color: 'error' }}
                  />
                </ListItem>
              )}
            </List>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setEmailDialogOpen(false)}>Close</Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

export default CampaignDetail;
